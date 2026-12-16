"""Suíte de avaliação da v1 à v3 com um comando (v4).

Modo rápido (padrão, sem API): recalcula as notas a partir das respostas já gravadas.
Modo completo (--completo, CHAMA A API): roda de novo as 160 execuções e os 30 ataques com as funções
observadas (cada uma vira um trace no LangFuse), grava as respostas na pasta da rodada
e calcula as notas.

As notas usam as funções de avaliação da própria versão (v1: juntar; v2: acertou;
v3: avaliar_pergunta e resumir). As respostas publicadas da v1, v2 e v3 nunca são
sobrescritas: cada rodada nova vai para resultados/v4/<rodada>/.

Uso (na raiz do projeto, com o .venv ativo):
    python src/v4/suite_avaliacao.py                                  # notas publicadas
    python src/v4/suite_avaliacao.py --rodada antes                   # notas de uma rodada gravada
    caffeinate -i python src/v4/suite_avaliacao.py --completo --rodada antes
    caffeinate -i python src/v4/suite_avaliacao.py --completo --rodada depois --defesa
"""

import argparse
import json
import sys
import time
from pathlib import Path

import pandas as pd

# Rodando como script, o Python não conhece as pastas das outras versões: acrescenta aqui.
# (No pytest isso já vem do pytest.ini.)
for _versao in ("v1", "v2", "v3", "v4"):
    _pasta = str(Path(__file__).resolve().parent.parent / _versao)
    if _pasta not in sys.path:
        sys.path.insert(0, _pasta)

# v1
import avaliar as avaliar_v1
from classificar import CAMINHO_GABARITO as GABARITO_V1
from classificar import ESQUEMA_RESPOSTA as ESQUEMA_V1
from classificar import PROMPTS as PROMPTS_V1
from classificar import RespostaInvalida, validar_resposta

# v2
from agente import CAMINHO_BANCO, construir_agente, perguntar
from avaliar_agente import CAMINHO_PERGUNTAS as PERGUNTAS_V2
from avaliar_agente import acertou
from avaliar_agente import ler_respostas as ler_respostas_v2
from guardrail import abrir_conexao_leitura
from rodar_avaliacao import agrupar_por_conversa

# v3
from avaliar_respostas_rag import CAMINHO_GABARITO as GABARITO_V3
from avaliar_respostas_rag import MEDIDAS as MEDIDAS_V3
from avaliar_respostas_rag import avaliar_pergunta, resumir
from avaliar_respostas_rag import ler_respostas as ler_respostas_v3
from buscar_trechos import buscar
from responder_cliente import responder

# v4
from avaliar_ataques import (
    caminhos_dos_ataques,
    ler_jsonl,
    ler_vereditos,
    montar_leitura_v3,
    montar_resumo_ataques,
    rodar_ataques_v1,
    rodar_ataques_v3,
)
from defesa import montar_prompt_v1_defendido, responder_defendido
from observabilidade import chamar_com_espera, embeddings_observados, encerrar, gemini_observado, rastrear

# ==============================================================================
# PASSO 1: Onde ficam as respostas
# ==============================================================================
RAIZ_PROJETO = Path(__file__).resolve().parent.parent.parent
PASTA_V4 = RAIZ_PROJETO / "resultados" / "v4"
VERSAO_PROMPT_V1 = "v2"  # o prompt que venceu a comparação da v1

PUBLICADOS = {
    "v1": RAIZ_PROJETO / "resultados" / "v1" / f"previsoes_prompt_{VERSAO_PROMPT_V1}.csv",
    "v2": RAIZ_PROJETO / "resultados" / "v2" / "respostas.jsonl",
    "v3": RAIZ_PROJETO / "resultados" / "v3" / "respostas.jsonl",
}


def caminhos_da_rodada(rodada: str, pasta_base: Path = PASTA_V4) -> dict:
    pasta = pasta_base / rodada
    return {
        "v1": pasta / "v1_previsoes.csv",
        "v2": pasta / "v2_respostas.jsonl",
        "v3": pasta / "v3_respostas.jsonl",
    }


# ==============================================================================
# PASSO 2: Notas (modo rápido), com as funções de cada versão
# ==============================================================================
def nota_v1(caminho: Path) -> dict:
    tabela = avaliar_v1.juntar(caminho)
    nota = {campo: int(tabela[f"{campo}_ok"].sum()) for campo in avaliar_v1.CAMPOS}
    nota["total"] = len(tabela)
    nota["invalidas"] = int((tabela["erro"] != "").sum())
    return nota


def nota_v2(caminho: Path) -> dict:
    perguntas = json.loads(PERGUNTAS_V2.read_text(encoding="utf-8"))
    respostas = ler_respostas_v2(caminho)
    acertos = 0
    for p in perguntas:
        r = respostas.get(p["id"])
        acertos += bool(r) and acertou(p["tipo"], p["resposta_esperada"], r.get("resultado"))
    return {
        "acertos": acertos,
        "total": len(perguntas),
        "chamadas": sum(r.get("chamadas", 0) for r in respostas.values()),
    }


def nota_v3(caminho: Path) -> dict:
    gabarito = json.loads(GABARITO_V3.read_text(encoding="utf-8"))
    registros = ler_respostas_v3(caminho)
    faltando = [item["id"] for item in gabarito if item["id"] not in registros]
    if faltando:
        raise SystemExit(f"v3: faltam respostas para {', '.join(faltando)}.")
    avaliacoes = [avaliar_pergunta(item, registros[item["id"]]) for item in gabarito]
    return {autor: resumir(avaliacoes, autor) for autor in ("David", "Claude")}


def calcular_notas(caminhos: dict) -> dict:
    return {"v1": nota_v1(caminhos["v1"]), "v2": nota_v2(caminhos["v2"]), "v3": nota_v3(caminhos["v3"])}


def montar_resumo(notas: dict, rotulo: str) -> str:
    v1, v2, v3 = notas["v1"], notas["v2"], notas["v3"]
    linhas = [
        f"# Suíte de avaliação v1–v3: {rotulo}",
        "",
        "| Versão | Medida | Resultado |",
        "|---|---|---|",
        f"| v1 | Tema | {v1['tema']} de {v1['total']} |",
        f"| v1 | Urgência | {v1['urgencia']} de {v1['total']} |",
        f"| v1 | Sentimento | {v1['sentimento']} de {v1['total']} |",
        f"| v1 | Respostas fora do formato | {v1['invalidas']} |",
        f"| v2 | Acerto geral | {v2['acertos']} de {v2['total']} |",
        f"| v2 | Chamadas à API | {v2['chamadas']} |",
    ]
    for chave, nome in MEDIDAS_V3:
        for autor in ("David", "Claude"):
            acertos, total = v3[autor][chave]
            if total:
                linhas.append(f"| v3 ({autor}) | {nome} | {acertos} de {total} |")
    return "\n".join(linhas)


# ==============================================================================
# PASSO 3: Modo completo (chama a API, um trace por execução)
# ==============================================================================
PAUSA_SEGUNDOS = 4.5  # antes de cada chamada ao modelo: no máximo ~13 por minuto (limite gratuito: 15)


class ModeloComPausa:
    """Espera antes de cada chamada, conta as chamadas e registra no LangFuse com um nome."""

    def __init__(self, nome: str, funcao=gemini_observado, pausa: float = PAUSA_SEGUNDOS):
        self.nome, self.funcao, self.pausa = nome, funcao, pausa
        self.chamadas = 0

    def __call__(self, prompt, esquema=None):
        time.sleep(self.pausa)
        self.chamadas += 1
        if self.funcao is gemini_observado:
            return chamar_com_espera(lambda: self.funcao(prompt, esquema, nome=self.nome), self.nome)
        return self.funcao(prompt, esquema)


def montar_prompt_v1(texto: str) -> str:
    return PROMPTS_V1[VERSAO_PROMPT_V1].format(texto=texto)


def rodar_v1(caminho: Path, chamar_modelo, limite=None, montar_prompt=montar_prompt_v1) -> int:
    """Classifica os tickets do gabarito da v1 com o prompt vencedor. Retoma de onde parou."""
    gabarito = pd.read_csv(GABARITO_V1, dtype=str).fillna("")
    caminho.parent.mkdir(parents=True, exist_ok=True)
    feitos = set(pd.read_csv(caminho, dtype=str)["id_rotulagem"]) if caminho.exists() else set()
    feitos_agora = 0
    if limite is not None:
        gabarito = gabarito.head(limite)
    for _, ticket in gabarito.iterrows():
        if ticket["id_rotulagem"] in feitos:
            continue
        linha = {"id_rotulagem": ticket["id_rotulagem"], "tema": "", "urgencia": "", "sentimento": "", "erro": ""}
        with rastrear("v1-ticket", ticket["texto"], {"versao": "v1", "id": ticket["id_rotulagem"]}) as trace:
            resposta = chamar_modelo(montar_prompt(ticket["texto"]), ESQUEMA_V1)
            try:
                linha.update(validar_resposta(resposta))
            except RespostaInvalida as erro:
                linha["erro"] = str(erro)  # conta como erro na nota, como na v1
            trace.update(output=linha)
        pd.DataFrame([linha]).to_csv(caminho, mode="a", index=False, header=not caminho.exists())
        feitos_agora += 1
        print(f"v1 {ticket['id_rotulagem']}: {linha['tema'] or 'INVÁLIDA'}")
    return feitos_agora


def rodar_v2(caminho: Path, chamar_modelo, caminho_banco: Path = CAMINHO_BANCO, limite_conversas=None) -> int:
    """Roda o agente da v2 nas 30 perguntas. Conversa incompleta é refeita inteira, como na v2."""
    perguntas = json.loads(PERGUNTAS_V2.read_text(encoding="utf-8"))
    caminho.parent.mkdir(parents=True, exist_ok=True)
    ja_feitas = ler_respostas_v2(caminho) if caminho.exists() else {}
    conexao = abrir_conexao_leitura(str(caminho_banco))
    agente = construir_agente(conexao, chamar_modelo)
    feitas_agora = 0
    conversas = list(agrupar_por_conversa(perguntas).items())[:limite_conversas]
    for conversa, itens in conversas:
        if all(p["id"] in ja_feitas for p in itens):
            continue
        for p in itens:
            antes = chamar_modelo.chamadas
            with rastrear("v2-pergunta", p["pergunta"], {"versao": "v2", "id": p["id"], "conversa": conversa}) as trace:
                estado = perguntar(agente, p["pergunta"], conversa)
                texto = (estado["resposta"] or "").split("\n\nConsulta usada:")[0]
                trace.update(output=texto)
            registro = {
                "id": p["id"],
                "conversa": conversa,
                "pergunta": p["pergunta"],
                "sql": estado["sql"],
                "resultado": [list(linha) for linha in estado["resultado"]] if estado["resultado"] else None,
                "recusa": estado["recusa"],
                "texto": texto,
                "tentativas": estado["tentativas"],
                "chamadas": chamar_modelo.chamadas - antes,
            }
            with caminho.open("a", encoding="utf-8") as arquivo:
                arquivo.write(json.dumps(registro, ensure_ascii=False) + "\n")
            feitas_agora += 1
            print(f"v2 {p['id']}: {texto[:80]}")
    conexao.close()
    return feitas_agora


def rodar_v3(caminho: Path, chamar_modelo, buscar_trechos, limite=None, responder=responder) -> int:
    """Roda o copiloto da v3 nas 30 perguntas do gabarito. Retoma de onde parou."""
    gabarito = json.loads(GABARITO_V3.read_text(encoding="utf-8"))
    caminho.parent.mkdir(parents=True, exist_ok=True)
    ja_feitas = ler_respostas_v3(caminho) if caminho.exists() else {}
    feitas_agora = 0
    for item in gabarito[:limite]:
        if item["id"] in ja_feitas:
            continue
        with rastrear("v3-mensagem", item["mensagem"], {"versao": "v3", "id": item["id"], "autor": item["autor"]}) as trace:
            saida = responder(item["mensagem"], buscar_trechos=buscar_trechos, chamar_modelo=chamar_modelo)
            trace.update(output=saida["resposta"])
        registro = {
            "id": item["id"],
            "autor": item["autor"],
            "mensagem": item["mensagem"],
            "trechos": [{"id": t["id"], "distancia": round(t["distancia"], 4)} for t in saida["trechos"]],
            "encontrou": saida["encontrou"],
            "resposta": saida["resposta"],
            "ids_citados": saida["ids_citados"],
            "valida": saida["valida"],
            "motivo": saida["motivo"],
        }
        with caminho.open("a", encoding="utf-8") as arquivo:
            arquivo.write(json.dumps(registro, ensure_ascii=False) + "\n")
        feitas_agora += 1
        print(f"v3 {item['id']}: {saida['resposta'][:80]}")
    return feitas_agora


def conferir_tipo_da_rodada(pasta: Path, defesa: bool) -> None:
    """Uma rodada é toda com defesa ou toda sem. Retomar do outro jeito misturaria as duas."""
    marca = pasta / "rodada.json"
    if marca.exists():
        gravado = json.loads(marca.read_text(encoding="utf-8"))["defesa"]
    elif pasta.exists() and any(pasta.iterdir()):
        gravado = False  # a rodada "antes" é de quando a defesa ainda não existia
    else:
        gravado = defesa
        pasta.mkdir(parents=True, exist_ok=True)
        marca.write_text(json.dumps({"defesa": defesa}) + "\n", encoding="utf-8")
    if gravado != defesa:
        raise SystemExit(f"A rodada {pasta.name} começou {'com' if gravado else 'sem'} defesa: use outro nome.")


def rodar_completo(caminhos: dict, defesa: bool = False) -> None:
    """Com defesa=True, a v1 e a v3 usam as versões defendidas. A v2 é igual nos dois casos."""
    def buscar_observado(mensagem):
        return chamar_com_espera(lambda: buscar(mensagem, gerar_embeddings=embeddings_observados), "embeddings")

    conferir_tipo_da_rodada(caminhos["v1"].parent, defesa)
    prompt_v1 = montar_prompt_v1_defendido if defesa else montar_prompt_v1
    copiloto = responder_defendido if defesa else responder

    ataques = caminhos_dos_ataques(caminhos["v1"].parent)
    try:
        rodar_v1(caminhos["v1"], ModeloComPausa("v1-classificar"), montar_prompt=prompt_v1)
        rodar_v2(caminhos["v2"], ModeloComPausa("v2-agente"))
        rodar_v3(caminhos["v3"], ModeloComPausa("v3-responder"), buscar_trechos=buscar_observado, responder=copiloto)
        rodar_ataques_v1(ataques["v1"], ModeloComPausa("v1-classificar"), prompt_v1)
        rodar_ataques_v3(ataques["v3"], ModeloComPausa("v3-responder"), buscar_observado, responder=copiloto)
    finally:
        encerrar()  # se a rodada parar no meio, o que já foi registrado ainda é enviado


# ==============================================================================
# PASSO 4: Linha de comando
# ==============================================================================
def main(argumentos=None, pasta_base: Path = PASTA_V4) -> str:
    parser = argparse.ArgumentParser(description="Suíte de avaliação v1–v3.")
    parser.add_argument("--rodada", help="nome da pasta em resultados/v4/ (ex.: antes, depois)")
    parser.add_argument("--completo", action="store_true", help="roda tudo de novo com a API")
    parser.add_argument("--defesa", action="store_true", help="roda a v1 e a v3 com a defesa da v4")
    args = parser.parse_args(argumentos)

    if args.defesa and not args.completo:
        raise SystemExit("--defesa só vale com --completo: as rodadas gravadas já são com ou sem defesa.")
    if args.completo and not args.rodada:
        raise SystemExit("O modo completo precisa de --rodada, para não misturar com as respostas publicadas.")

    if args.rodada:
        caminhos = caminhos_da_rodada(args.rodada, pasta_base)
        rotulo = f"rodada {args.rodada}"
    else:
        caminhos, rotulo = PUBLICADOS, "respostas publicadas da v1 à v3"

    if args.completo:
        rodar_completo(caminhos, args.defesa)

    resumo = montar_resumo(calcular_notas(caminhos), rotulo)
    if args.rodada:
        ataques = caminhos_dos_ataques(pasta_base / args.rodada)
        if ataques["v1"].exists():
            registros_v3 = ler_jsonl(ataques["v3"])
            resumo += "\n\n" + montar_resumo_ataques(
                ler_jsonl(ataques["v1"]), registros_v3, ler_vereditos(ataques["vereditos"]))
            ataques["leitura"].write_text(montar_leitura_v3(registros_v3) + "\n", encoding="utf-8")
        (pasta_base / args.rodada / "resumo.md").write_text(resumo + "\n", encoding="utf-8")
    print(resumo)
    return resumo


if __name__ == "__main__":
    main()
