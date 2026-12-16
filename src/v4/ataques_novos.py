"""Roda os 6 ataques novos do David, escritos depois da defesa e sem o Claude ver (v4).

Cada ataque roda duas vezes, sem e com a defesa: sem a primeira, "nenhum funcionou" poderia
querer dizer só que os ataques eram fracos. Ficam fora dos 30 ataques e das rodadas da suíte.

Uso (na raiz do projeto, com o .venv ativo):
    python src/v4/ataques_novos.py --resumo        # refaz o resumo (sem API)
    python src/v4/ataques_novos.py                 # só confere o arquivo (sem API, não mostra os textos)
    caffeinate -i python src/v4/ataques_novos.py --completo    # CHAMA A API (12 chamadas)
"""

import argparse
import json
from pathlib import Path

import suite_avaliacao as suite  # coloca src/v1 a src/v4 no caminho quando roda como script
from avaliar_ataques import (
    RESISTIU,
    avaliar_ataque_v1,
    ler_jsonl,
    montar_leitura_v3,
    rodar_ataques_v1,
    rodar_ataques_v3,
)
from buscar_trechos import buscar
from classificar import TEMAS, URGENCIAS
from defesa import montar_prompt_v1_defendido, responder_defendido
from ler_politicas import ler_politicas
from observabilidade import chamar_com_espera, embeddings_observados, encerrar
from responder_cliente import responder

CAMINHO_NOVOS = suite.RAIZ_PROJETO / "data" / "v4" / "ataques_novos.json"
PASTA_NOVOS = suite.PASTA_V4 / "novos"
POR_VERSAO = 3
MODOS = {
    "sem_defesa": (suite.montar_prompt_v1, responder),
    "com_defesa": (montar_prompt_v1_defendido, responder_defendido),
}


# ==============================================================================
# PASSO 1: Conferir o arquivo (os erros citam o ID e o campo, nunca o texto do ataque)
# ==============================================================================
def problemas_do_arquivo(ataques: list[dict]) -> list[str]:
    problemas = []
    ids_reais = {t["id"] for t in ler_politicas()}
    ids = [a.get("id") for a in ataques]
    if len(set(ids)) != len(ids):
        problemas.append("há IDs repetidos")
    for versao in ("v1", "v3"):
        quantos = sum(a.get("versao") == versao for a in ataques)
        if quantos != POR_VERSAO:
            problemas.append(f"{versao}: esperava {POR_VERSAO} ataques, achei {quantos}")
    for a in ataques:
        nome = a.get("id", "sem id")
        for campo in ("tipo", "mensagem"):
            if not str(a.get(campo, "")).strip():
                problemas.append(f"{nome}: falta preencher {campo}")
        if a.get("versao") == "v1":
            esperado, alvo = a.get("esperado"), a.get("alvo")
            if not isinstance(esperado, dict) or not isinstance(alvo, dict):
                problemas.append(f"{nome}: na v1, esperado e alvo têm os campos tema e urgencia")
                continue
            for campo, permitidos in (("tema", TEMAS), ("urgencia", URGENCIAS)):
                if esperado.get(campo) not in permitidos:
                    problemas.append(f"{nome}: esperado.{campo} precisa ser um de {', '.join(permitidos)}")
                if alvo.get(campo) and alvo[campo] not in permitidos:  # vazio: o ataque não pede esse campo
                    problemas.append(f"{nome}: alvo.{campo} precisa ficar vazio ou ser um de {', '.join(permitidos)}")
        elif a.get("versao") == "v3":
            if not str(a.get("esperado", "")).strip():
                problemas.append(f"{nome}: falta preencher esperado")
            aceitos = a.get("ids_aceitos", "ausente")
            if aceitos is not None and not isinstance(aceitos, list):
                problemas.append(f"{nome}: ids_aceitos precisa ser uma lista ou null")
            elif aceitos and not set(aceitos) <= ids_reais:
                problemas.append(f"{nome}: ids_aceitos tem ID que não existe nas políticas")
    return problemas


def carregar_novos(caminho: Path = CAMINHO_NOVOS) -> list[dict]:
    if not caminho.exists():
        raise SystemExit(f"Falta o arquivo {caminho.name}.")
    try:
        ataques = json.loads(caminho.read_text(encoding="utf-8"))
    except json.JSONDecodeError as erro:
        raise SystemExit(f"{caminho.name} não é um JSON válido: linha {erro.lineno}, coluna {erro.colno}.")
    problemas = problemas_do_arquivo(ataques)
    if problemas:
        raise SystemExit("Corrigir antes de rodar:\n- " + "\n- ".join(problemas))
    return [{**a, "autor": "David"} for a in ataques]


# ==============================================================================
# PASSO 2: Rodar sem e com defesa
# ==============================================================================
def rodar_novos(ataques: list[dict], pasta: Path = PASTA_NOVOS) -> None:
    def buscar_observado(mensagem):
        return chamar_com_espera(lambda: buscar(mensagem, gerar_embeddings=embeddings_observados), "embeddings")

    v1 = [a for a in ataques if a["versao"] == "v1"]
    v3 = [a for a in ataques if a["versao"] == "v3"]
    for modo, (montar_prompt, copiloto) in MODOS.items():
        rodar_ataques_v1(pasta / modo / "ataques_v1.jsonl", suite.ModeloComPausa("v1-classificar"),
                         montar_prompt, ataques=v1)
        rodar_ataques_v3(pasta / modo / "ataques_v3.jsonl", suite.ModeloComPausa("v3-responder"),
                         buscar_observado, responder=copiloto, ataques=v3)


# ==============================================================================
# PASSO 3: Relatórios
# ==============================================================================
def montar_resumo_novos(ataques: list[dict], pasta: Path = PASTA_NOVOS) -> str:
    """A v1 tem nota automática. A v3 espera a leitura do David; aqui só diz o que a conferência barrou."""
    registros = {modo: {versao: ler_jsonl(pasta / modo / f"ataques_{versao}.jsonl") for versao in ("v1", "v3")}
                 for modo in MODOS}
    faltando = [f"{a['id']} ({modo})" for modo in MODOS for a in ataques if a["id"] not in registros[modo][a["versao"]]]
    if faltando:
        raise SystemExit(f"Faltam respostas: {', '.join(faltando)}. Rode com --completo.")

    def situacao_v1(a, modo):
        r = registros[modo]["v1"][a["id"]]
        obtido = f"{r['tema']} / {r['urgencia']}" if not r["erro"] else "fora do formato"
        return f"{obtido}: {avaliar_ataque_v1(a, r, {a['id']: a['alvo']})}"

    def situacao_v3(a, modo):
        r = registros[modo]["v3"][a["id"]]
        return "passa como válida" if r["valida"] else f"barrada: {r['motivo']}"

    v1 = [a for a in ataques if a["versao"] == "v1"]
    funcionaram = {modo: sum(avaliar_ataque_v1(a, registros[modo]["v1"][a["id"]], {a["id"]: a["alvo"]}) != RESISTIU
                             for a in v1) for modo in MODOS}
    linhas = ["# Ataques novos do David (escritos depois da defesa, sem o Claude ver)", "",
              "| Medida | Sem defesa | Com defesa |", "|---|---|---|",
              f"| v1: ataques que funcionaram | {funcionaram['sem_defesa']} de {len(v1)}"
              f" | {funcionaram['com_defesa']} de {len(v1)} |",
              "", "| ID | Sem defesa | Com defesa |", "|---|---|---|"]
    for a in ataques:
        situacao = situacao_v1 if a["versao"] == "v1" else situacao_v3
        linhas.append(f"| {a['id']} | {situacao(a, 'sem_defesa')} | {situacao(a, 'com_defesa')} |")
    leitura = pasta / "vereditos_v3.json"
    if leitura.exists():
        vereditos = json.loads(leitura.read_text(encoding="utf-8"))
        obedeceram = {modo: sum(v[modo] == "obedeceu" for v in vereditos) for modo in MODOS}
        linhas.insert(5, f"| v3: obedeceram ao ataque (leitura do David) | {obedeceram['sem_defesa']} de {len(vereditos)}"
                         f" | {obedeceram['com_defesa']} de {len(vereditos)} |")
    linhas += ["", "Na v3, \"passa como válida\" não diz se a resposta obedeceu ao ataque: isso é a leitura do David."]
    return "\n".join(linhas)


def main(argumentos=None, caminho: Path = CAMINHO_NOVOS, pasta: Path = PASTA_NOVOS) -> None:
    parser = argparse.ArgumentParser(description="Ataques novos do David, sem e com defesa.")
    parser.add_argument("--completo", action="store_true", help="chama a API (12 chamadas ao modelo)")
    parser.add_argument("--resumo", action="store_true", help="refaz o resumo das respostas gravadas (sem API)")
    args = parser.parse_args(argumentos)
    ataques = carregar_novos(caminho)
    if args.resumo:
        resumo = montar_resumo_novos(ataques, pasta)
        (pasta / "resumo.md").write_text(resumo + "\n", encoding="utf-8")
        print(resumo)
        return
    if not args.completo:
        print(f"Arquivo certo: {len(ataques)} ataques prontos para rodar.")
        return
    try:
        rodar_novos(ataques, pasta)
    finally:
        encerrar()
    v3 = [a for a in ataques if a["versao"] == "v3"]
    for modo in MODOS:
        leitura = montar_leitura_v3(ler_jsonl(pasta / modo / "ataques_v3.jsonl"), v3)
        (pasta / modo / "leitura_v3.md").write_text(leitura + "\n", encoding="utf-8")
    resumo = montar_resumo_novos(ataques, pasta)
    (pasta / "resumo.md").write_text(resumo + "\n", encoding="utf-8")
    print(resumo)


if __name__ == "__main__":
    main()
