"""Agente da v2 no Postgres: o mesmo grafo, com o dialeto, o guardrail e a execução trocados.

O prompt nasce do prompt da v2, com as trocas listadas em TROCAS e nada mais. Se a v2 mudar, o
programa para aqui, em vez de usar um prompt diferente do medido.
"""

import json
from typing import Callable

import psycopg
from langgraph.checkpoint.memory import InMemorySaver
from langgraph.graph import END, START, StateGraph

from agente import (
    CONTEXTO_BANCO,
    ESQUEMA_GERAR,
    MAX_LINHAS_NO_PROMPT,
    MAX_TENTATIVAS,
    PROMPT_GERAR,
    PROMPT_RESPONDER,
    Estado,
    texto_do_historico,
)
from guardrail import ConsultaRecusada
from guardrail_postgres import conferir_consulta, consultar

# ==============================================================================
# PASSO 1: O que muda no prompt da v2
# ==============================================================================
TROCAS = [
    ("Banco SQLite da Vereda", "Banco PostgreSQL da Vereda"),
    ("- data_abertura TEXT no formato 'AAAA-MM-DD HH:MM:SS'\n- data_resolucao TEXT no mesmo formato; vazia",
     "- data_abertura TIMESTAMP\n- data_resolucao TIMESTAMP; vazia"),
    ("valor = '2026-11-30 23:59:59'.", "valor = '2026-11-30 23:59:59' (coluna valor TIMESTAMP)."),
    ("(julianday(fim) - julianday(inicio)) * 24.", "EXTRACT(EPOCH FROM fim - inicio) / 3600."),
    ("(use date() para ignorar a hora)",
     "(use data_abertura::date para ignorar a hora; uma data menos outra dá os dias)"),
]


def trocar(texto: str, trocas: list[tuple[str, str]]) -> str:
    for antes, depois in trocas:
        if texto.count(antes) != 1:
            raise RuntimeError(f"O prompt da v2 mudou: não achei {antes!r} exatamente uma vez.")
        texto = texto.replace(antes, depois)
    return texto


CONTEXTO_POSTGRES = trocar(CONTEXTO_BANCO, TROCAS)
PROMPT_GERAR_POSTGRES = trocar(PROMPT_GERAR, [("consultas SQL (SQLite)", "consultas SQL (PostgreSQL)")])


# ==============================================================================
# PASSO 2: O grafo (os mesmos nós e caminhos da v2)
# ==============================================================================
def construir_agente_postgres(chamar_modelo: Callable, executar_consulta: Callable = consultar):
    """Devolve o agente compilado, para usar com a função `perguntar` da v2."""

    def falhou(estado: Estado, motivo: str) -> dict:
        return {"erro": motivo, "tentativas": estado["tentativas"] + 1}

    def gerar_sql(estado: Estado) -> dict:
        erro_anterior = ""
        if estado["erro"]:
            erro_anterior = (
                f"\nA tentativa anterior falhou.\nConsulta anterior: {estado['sql']}\n"
                f"Problema: {estado['erro']}\nCorrija a consulta.\n"
            )
        texto = chamar_modelo(PROMPT_GERAR_POSTGRES.format(
            contexto=CONTEXTO_POSTGRES,
            historico=texto_do_historico(estado["historico"]),
            pergunta=estado["pergunta"],
            erro_anterior=erro_anterior,
        ), ESQUEMA_GERAR)
        try:
            dados = json.loads(texto)
        except (json.JSONDecodeError, TypeError):
            return falhou(estado, "A resposta não veio em JSON. Devolva só o JSON pedido.")
        if not isinstance(dados, dict):
            return falhou(estado, "A resposta precisa ser um objeto JSON com 'sql' ou 'recusa'.")
        if dados.get("recusa"):
            return {"recusa": dados["recusa"], "erro": None}
        if dados.get("sql"):
            return {"sql": dados["sql"], "erro": None}
        return falhou(estado, "O JSON veio sem 'sql' e sem 'recusa'.")

    def conferir(estado: Estado) -> dict:
        try:
            return {"sql_pronta": conferir_consulta(estado["sql"]), "erro": None}
        except ConsultaRecusada as recusa:
            return falhou(estado, str(recusa))

    def executar(estado: Estado) -> dict:
        try:
            colunas, linhas = executar_consulta(estado["sql_pronta"])
        except psycopg.errors.QueryCanceled:
            return falhou(estado, "A consulta demorou demais e foi cancelada. Escreva uma mais simples.")
        except psycopg.OperationalError:
            raise  # o banco caiu: não é erro da consulta, e tentar de novo gastaria chamadas
        except psycopg.Error as erro:  # coluna que não existe, tipo errado...
            return falhou(estado, f"Erro do PostgreSQL: {erro}")
        if not linhas:
            return falhou(estado, "A consulta não devolveu nenhuma linha. Confira filtros e valores.")
        return {"colunas": colunas, "resultado": linhas}

    def responder(estado: Estado) -> dict:
        texto = chamar_modelo(PROMPT_RESPONDER.format(
            pergunta=estado["pergunta"], sql=estado["sql"], colunas=estado["colunas"],
            linhas=estado["resultado"][:MAX_LINHAS_NO_PROMPT],
        ), None).strip()
        return {"resposta": texto, "historico": [
            {"pergunta": estado["pergunta"], "sql": estado["sql"], "resposta": texto}]}

    def recusar(estado: Estado) -> dict:
        resposta = f"Não posso responder a essa pergunta: {estado['recusa']}"
        return {"resposta": resposta, "historico": [
            {"pergunta": estado["pergunta"], "sql": None, "resposta": resposta}]}

    def desistir(estado: Estado) -> dict:
        return {"resposta": f"Não consegui responder depois de {MAX_TENTATIVAS} tentativas.", "historico": [
            {"pergunta": estado["pergunta"], "sql": estado["sql"], "resposta": "não consegui responder"}]}

    def depois_de_falha_ou(proximo: str):
        def rota(estado: Estado) -> str:
            if estado["erro"] is None:
                return proximo
            return "desistir" if estado["tentativas"] >= MAX_TENTATIVAS else "gerar_sql"
        return rota

    def depois_de_gerar(estado: Estado) -> str:
        return "recusar" if estado["recusa"] else depois_de_falha_ou("conferir")(estado)

    grafo = StateGraph(Estado)
    for nome, funcao in [("gerar_sql", gerar_sql), ("conferir", conferir), ("executar", executar),
                         ("responder", responder), ("recusar", recusar), ("desistir", desistir)]:
        grafo.add_node(nome, funcao)
    grafo.add_edge(START, "gerar_sql")
    grafo.add_conditional_edges("gerar_sql", depois_de_gerar, ["conferir", "recusar", "gerar_sql", "desistir"])
    grafo.add_conditional_edges("conferir", depois_de_falha_ou("executar"), ["executar", "gerar_sql", "desistir"])
    grafo.add_conditional_edges("executar", depois_de_falha_ou("responder"), ["responder", "gerar_sql", "desistir"])
    for fim in ("responder", "recusar", "desistir"):
        grafo.add_edge(fim, END)
    return grafo.compile(checkpointer=InMemorySaver())
