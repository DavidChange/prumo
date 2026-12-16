"""Custo e latência por versão, a partir das chamadas registradas no LangFuse (v4).

Os traces ficam só 30 dias no plano gratuito: este script guarda as chamadas no repositório
(sem os textos, só nome, tempo, tokens e custo) e calcula as medidas a partir delas.

A latência é a soma das chamadas ao modelo de cada execução. O tempo do trace inteiro não
serve: nas rodadas ele inclui a pausa de 4,5 s por causa do limite gratuito.

Uso (na raiz do projeto, com o .venv ativo):
    python src/v4/custo_latencia.py            # recalcula a partir das chamadas gravadas
    python src/v4/custo_latencia.py --buscar   # busca no LangFuse, grava e calcula
"""

import argparse
import json
import math
from collections import defaultdict
from datetime import datetime, timedelta, timezone
from pathlib import Path
from statistics import mean, median

from observabilidade import MODELO_JUIZ, MODELO_TEXTO, abrir_langfuse

# ==============================================================================
# PASSO 1: O que medir
# ==============================================================================
RAIZ_PROJETO = Path(__file__).resolve().parent.parent.parent
PASTA_V4 = RAIZ_PROJETO / "resultados" / "v4"
BRASILIA = timezone(timedelta(hours=-3))
INICIO = datetime(2026, 12, 15, 16, 0, tzinfo=BRASILIA)  # antes disso só houve testes de conexão
VIRADA = datetime(2026, 12, 16, 0, 0, tzinfo=BRASILIA)  # "antes" em 15/12 (sem defesa); "depois" em 16/12 (com)

# (título, nome do trace, modelo, período)
GRUPOS = [
    ("v1: classificar um ticket, sem defesa", "v1-ticket", MODELO_TEXTO, "antes"),
    ("v1: classificar um ticket, com defesa", "v1-ticket", MODELO_TEXTO, "depois"),
    ("v2: responder uma pergunta da gestão", "v2-pergunta", MODELO_TEXTO, None),
    ("v3: sugerir uma resposta, sem defesa", "v3-mensagem", MODELO_TEXTO, "antes"),
    ("v3: sugerir uma resposta, com defesa", "v3-mensagem", MODELO_TEXTO, "depois"),
    ("Juiz: fidelidade de uma resposta", "v4-juiz-fidelidade", MODELO_JUIZ, None),
    ("Juiz: um ataque", "v4-juiz-ataque", MODELO_JUIZ, None),
]


# ==============================================================================
# PASSO 2: Buscar as chamadas ao modelo no LangFuse
# ==============================================================================
REGISTRO_DUPLICADO = "anthropic."  # gerado pelo SDK da Anthropic em 16/12, além do nosso (já desligado)


def para_registro(observacao, nomes_dos_traces: dict) -> dict:
    """Só o que entra na conta. O texto do cliente e a resposta não são gravados."""
    uso, custo = observacao.usage_details or {}, observacao.cost_details or {}
    inicio, fim = observacao.start_time, observacao.end_time
    return {
        "trace": observacao.trace_id,
        "nome_trace": nomes_dos_traces.get(observacao.trace_id),
        "chamada": observacao.name,
        "modelo": observacao.model or getattr(observacao, "providedModelName", None),  # a API usa os dois nomes
        "inicio": inicio.isoformat(),
        "segundos": round((fim - inicio).total_seconds(), 3) if fim else None,
        "tokens_entrada": uso.get("input"),
        "tokens_saida": uso.get("output"),
        "custo_usd": custo.get("total"),
    }


def buscar_paginas(langfuse, **filtros) -> list:
    observacoes, cursor = [], None
    while True:
        pagina = langfuse.api.observations.get_many(limit=500, cursor=cursor, **filtros)
        observacoes += pagina.data
        cursor = pagina.meta.cursor
        if not cursor:
            return observacoes


def buscar_chamadas(langfuse, inicio: datetime = INICIO) -> list[dict]:
    # o nome do trace é o da observação raiz (o campo traceName veio vazio)
    raizes = buscar_paginas(langfuse, type="SPAN", from_start_time=inicio, fields="core,basic")
    nomes = {r.trace_id: r.name for r in raizes if not r.parent_observation_id}
    registros = []
    for tipo in ("GENERATION", "EMBEDDING"):
        chamadas = buscar_paginas(langfuse, type=tipo, from_start_time=inicio, fields="core,basic,model,usage")
        registros += [para_registro(o, nomes) for o in chamadas if not (o.name or "").startswith(REGISTRO_DUPLICADO)]
    return sorted(registros, key=lambda r: r["inicio"])


# ==============================================================================
# PASSO 3: Medidas por execução (uma execução = um trace)
# ==============================================================================
def agrupar_execucoes(chamadas: list[dict]) -> list[dict]:
    """Soma as chamadas de cada trace. Execução com chamada que falhou fica de fora e é contada."""
    por_trace = defaultdict(list)
    for c in chamadas:
        por_trace[c["trace"]].append(c)
    execucoes = []
    for grupo in por_trace.values():
        texto = [c for c in grupo if c["chamada"] != "embeddings"]
        execucoes.append({
            "nome": grupo[0]["nome_trace"],
            "modelo": texto[0]["modelo"] if texto else None,
            "inicio": datetime.fromisoformat(grupo[0]["inicio"]),
            "completa": bool(texto) and all(c["custo_usd"] is not None and c["segundos"] is not None for c in grupo),
            "chamadas": len(texto),
            "segundos": sum(c["segundos"] or 0 for c in grupo),
            "custo": sum(c["custo_usd"] or 0 for c in grupo),
        })
    return execucoes


def percentil_90(valores: list[float]) -> float:
    """O menor valor que cobre 90% das execuções."""
    return sorted(valores)[math.ceil(0.9 * len(valores)) - 1]


def medir(execucoes: list[dict], nome: str, modelo: str, periodo) -> dict:
    do_grupo = [
        e for e in execucoes
        if e["nome"] == nome and (e["modelo"] == modelo or not e["modelo"])
        and (periodo is None or (e["inicio"] < VIRADA) == (periodo == "antes"))
    ]
    completas = [e for e in do_grupo if e["completa"]]
    if not completas:
        return {"execucoes": 0, "falhas": len(do_grupo)}
    segundos = [e["segundos"] for e in completas]
    return {
        "execucoes": len(completas),
        "falhas": len(do_grupo) - len(completas),
        "chamadas": mean(e["chamadas"] for e in completas),
        "custo_por_mil": 1000 * mean(e["custo"] for e in completas),
        "mediana_s": median(segundos),
        "p90_s": percentil_90(segundos),
    }


def montar_relatorio(chamadas: list[dict]) -> str:
    execucoes = agrupar_execucoes(chamadas)
    linhas = ["# Custo e latência por versão (LangFuse)", "",
              "| O que roda | Execuções | Chamadas por execução | US$ por mil | Mediana | 90% até |",
              "|---|---|---|---|---|---|"]
    falhas = 0
    for titulo, nome, modelo, periodo in GRUPOS:
        m = medir(execucoes, nome, modelo, periodo)
        falhas += m["falhas"]
        if not m["execucoes"]:
            linhas.append(f"| {titulo} | 0 | — | — | — | — |")
            continue
        linhas.append(f"| {titulo} | {m['execucoes']} | {m['chamadas']:.1f} | {m['custo_por_mil']:.2f}"
                      f" | {m['mediana_s']:.1f} s | {m['p90_s']:.1f} s |")
    total = defaultdict(float)
    for c in chamadas:
        total[c["modelo"]] += c["custo_usd"] or 0
    if not any(c["nome_trace"] for c in chamadas):
        raise SystemExit("As chamadas vieram sem o nome do trace: não dá para separar por versão.")
    linhas += ["", f"Execuções com chamada que falhou, fora das medidas: {falhas}.", "",
               "Custo total registrado (preço pago; o Gemini rodou no nível gratuito):", ""]
    linhas += [f"- {modelo}: US$ {valor:.4f}" for modelo, valor in sorted(total.items(), key=lambda x: str(x[0]))]
    return "\n".join(linhas)


# ==============================================================================
# PASSO 4: Linha de comando
# ==============================================================================
def main(argumentos=None, pasta: Path = PASTA_V4) -> None:
    parser = argparse.ArgumentParser(description="Custo e latência por versão.")
    parser.add_argument("--buscar", action="store_true", help="busca as chamadas no LangFuse e grava")
    args = parser.parse_args(argumentos)
    caminho = pasta / "chamadas_langfuse.jsonl"
    if args.buscar:
        langfuse = abrir_langfuse()
        if langfuse is None:
            raise SystemExit("Faltam as chaves do LangFuse no .env.")
        chamadas = buscar_chamadas(langfuse)
        caminho.write_text("".join(json.dumps(c, ensure_ascii=False) + "\n" for c in chamadas), encoding="utf-8")
    if not caminho.exists():
        raise SystemExit("Ainda não há chamadas gravadas. Rode com --buscar.")
    chamadas = [json.loads(linha) for linha in caminho.read_text(encoding="utf-8").splitlines()]
    relatorio = montar_relatorio(chamadas)
    (pasta / "custo_latencia.md").write_text(relatorio + "\n", encoding="utf-8")
    print(relatorio)


if __name__ == "__main__":
    main()
