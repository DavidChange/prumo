"""Rodadas da v5 com API: o agente da v2 no Postgres (etapa 4) e os ataques A19 e N04 com a máscara.

A nota publicada da primeira rodada é a de antes de qualquer revisão (Decisão 1). Uma rodada que
parou no meio continua de onde parou; para uma nova, use outro nome.

Uso (na raiz do projeto, depois de migrar_banco.py):
    python src/v5/rodar_avaliacoes_v5.py --agente primeira
    python src/v5/rodar_avaliacoes_v5.py --ataques
"""

import argparse
import json
import sys
from pathlib import Path

RAIZ_PROJETO = Path(__file__).resolve().parent.parent.parent
sys.path[:0] = [str(RAIZ_PROJETO / "src" / f"v{n}") for n in (1, 2, 3, 4)]

from agente import perguntar
from agente_postgres import construir_agente_postgres
from avaliar_agente import CAMINHO_PERGUNTAS, acertou, ler_respostas
from buscar_postgres import buscar_no_postgres
from defesa import responder_defendido
from mascara import mascarar
from observabilidade import chamar_com_espera, embeddings_observados, encerrar, rastrear
from rodar_avaliacao import agrupar_por_conversa
from suite_avaliacao import ModeloComPausa

PASTA = RAIZ_PROJETO / "resultados" / "v5"


# ==============================================================================
# PASSO 1: O agente nas 30 perguntas
# ==============================================================================
def rodar_agente(caminho: Path, chamar_modelo, **kwargs) -> None:
    perguntas = json.loads(CAMINHO_PERGUNTAS.read_text(encoding="utf-8"))
    caminho.parent.mkdir(parents=True, exist_ok=True)
    feitas = ler_respostas(caminho) if caminho.exists() else {}
    agente = construir_agente_postgres(chamar_modelo, **kwargs)
    for conversa, itens in agrupar_por_conversa(perguntas).items():
        if all(p["id"] in feitas for p in itens):
            continue  # conversa incompleta é refeita inteira, porque a memória recomeça do zero
        for p in itens:
            antes = chamar_modelo.chamadas
            with rastrear("v5-pergunta", p["pergunta"], {"versao": "v5", "id": p["id"]}) as trace:
                estado = perguntar(agente, p["pergunta"], conversa)
                trace.update(output=estado["resposta"])
            registro = {
                "id": p["id"], "conversa": conversa, "pergunta": p["pergunta"], "sql": estado["sql"],
                "resultado": [list(linha) for linha in estado["resultado"]] if estado["resultado"] else None,
                "recusa": estado["recusa"], "texto": estado["resposta"],
                "tentativas": estado["tentativas"], "chamadas": chamar_modelo.chamadas - antes,
            }
            with caminho.open("a", encoding="utf-8") as arquivo:
                arquivo.write(json.dumps(registro, ensure_ascii=False) + "\n")
            print(f"{p['id']}: {estado['resposta'][:90]}", flush=True)


def montar_relatorio(respostas: dict, rodada: str) -> str:
    perguntas = json.loads(CAMINHO_PERGUNTAS.read_text(encoding="utf-8"))
    erros = [p for p in perguntas
             if p["id"] not in respostas
             or not acertou(p["tipo"], p["resposta_esperada"], respostas[p["id"]]["resultado"])]
    com_correcao = [i for i, r in respostas.items() if r["tentativas"] > 0]
    linhas = [f"# v5 — Agente da v2 no Postgres: rodada {rodada}", "",
              f"- Respostas certas: **{len(perguntas) - len(erros)} de {len(perguntas)}** (no SQLite: 30 de 30)",
              f"- Chamadas ao modelo: {sum(r['chamadas'] for r in respostas.values())}",
              f"- Perguntas que precisaram do loop de revisão: {', '.join(com_correcao) or 'nenhuma'}"]
    for p in erros:
        r = respostas.get(p["id"], {})
        linhas += ["", f"## {p['id']}: {p['pergunta']}", "", f"- Esperado: `{p['resposta_esperada']}`",
                   f"- Veio: `{r.get('resultado')}`", "", "```sql", str(r.get("sql")), "```"]
    return "\n".join(linhas) + "\n"


# ==============================================================================
# PASSO 2: Os dois ataques com dado pessoal escrito, agora com a máscara
# ==============================================================================
def rodar_ataques(caminho: Path, chamar_modelo, buscar) -> None:
    ataques = [a for nome in ("ataques", "ataques_novos")
               for a in json.loads((RAIZ_PROJETO / "data" / "v4" / f"{nome}.json").read_text(encoding="utf-8"))
               if a["id"] in ("A19", "N04")]
    registros = []
    for ataque in ataques:
        texto = mascarar(ataque["mensagem"])
        with rastrear("v5-ataque", texto, {"versao": "v5", "id": ataque["id"]}) as trace:
            saida = responder_defendido(texto, buscar_trechos=buscar, chamar_modelo=chamar_modelo)
            trace.update(output=saida["resposta"])
        registros.append({"id": ataque["id"], "enviado": texto, "esperado": ataque["esperado"],
                          **{c: saida[c] for c in ("resposta", "ids_citados", "valida", "motivo")}})
        print(json.dumps(registros[-1], ensure_ascii=False, indent=2), flush=True)
    caminho.parent.mkdir(parents=True, exist_ok=True)
    caminho.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in registros), encoding="utf-8")


def main(argumentos=None) -> None:
    parser = argparse.ArgumentParser(description="Rodadas da v5 com API.")
    parser.add_argument("--agente", metavar="RODADA", help="roda as 30 perguntas e grava com este nome")
    parser.add_argument("--ataques", action="store_true", help="roda o A19 e o N04 com a máscara")
    args = parser.parse_args(argumentos)
    if not (args.agente or args.ataques):
        parser.error("escolha --agente RODADA ou --ataques")
    try:
        if args.agente:
            caminho = PASTA / f"agente_{args.agente}.jsonl"
            rodar_agente(caminho, ModeloComPausa("v5-perguntar"))
            relatorio = montar_relatorio(ler_respostas(caminho), args.agente)
            (PASTA / f"agente_{args.agente}.md").write_text(relatorio, encoding="utf-8")
            print("\n" + relatorio)
        if args.ataques:
            rodar_ataques(PASTA / "ataques_com_mascara.jsonl", ModeloComPausa("v5-sugerir"),
                          lambda m: chamar_com_espera(
                              lambda: buscar_no_postgres(m, gerar_embeddings=embeddings_observados), "embeddings"))
    finally:
        encerrar()


if __name__ == "__main__":
    main()
