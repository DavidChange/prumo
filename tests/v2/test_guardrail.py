"""Testes do guardrail da v2 (src/v2/guardrail.py).

Não chamam o Gemini nem usam o data/prumo.db: cada teste cria um banco temporário
com as mesmas tabelas (tickets e parametros) e mais uma tabela proibida (outra).
Uso (na raiz do projeto, com o .venv ativo):
    pytest
"""

import json
import sqlite3
from pathlib import Path

import pytest

from guardrail import (
    LIMITE_LINHAS,
    ConsultaRecusada,
    abrir_conexao_leitura,
    conferir_consulta,
)

PERGUNTAS = Path(__file__).resolve().parents[2] / "data" / "v2" / "perguntas.json"


@pytest.fixture
def conexao(tmp_path):
    """Banco temporário com 150 tickets, aberto só para leitura, como no agente."""
    caminho = tmp_path / "teste.db"
    escrita = sqlite3.connect(caminho)
    escrita.execute(
        "CREATE TABLE tickets (ticket_id TEXT, cliente_id TEXT, tema TEXT, canal TEXT, "
        "prioridade TEXT, status TEXT, data_abertura TEXT, data_resolucao TEXT)"
    )
    escrita.execute("CREATE TABLE parametros (nome TEXT, valor TEXT)")
    escrita.execute("CREATE TABLE outra (segredo TEXT)")
    escrita.executemany(
        "INSERT INTO tickets VALUES (?, 'CLI-001', 'pix', 'email', 'alta', 'resolvido', "
        "'2026-11-01 10:00:00', '2026-11-01 12:00:00')",
        [(f"TKT-{i:04d}",) for i in range(150)],
    )
    escrita.execute("INSERT INTO parametros VALUES ('data_corte', '2026-11-30 23:59:59')")
    escrita.commit()
    escrita.close()
    conexao = abrir_conexao_leitura(str(caminho))
    yield conexao
    conexao.close()


# 0. Caminho feliz: consultas de leitura nas tabelas permitidas passam e saem embrulhadas.
#    Sem este teste, um guardrail que recusasse tudo passaria em todos os outros.
@pytest.mark.parametrize("sql", [
    "SELECT COUNT(*) FROM tickets",
    "select count(*) from tickets where tema = 'pix'",          # minúsculas
    "SELECT COUNT(*) FROM tickets;",                             # um ";" no final
    "WITH t AS (SELECT tema FROM tickets) SELECT COUNT(*) FROM t",
    "SELECT valor FROM parametros WHERE nome = 'data_corte'",
])
def test_consulta_de_leitura_passa(conexao, sql):
    pronta = conferir_consulta(sql, conexao)
    assert pronta.startswith("SELECT * FROM (")
    assert pronta.endswith(f") LIMIT {LIMITE_LINHAS}")
    conexao.execute(pronta).fetchall()  # e executa sem erro


# 1. Limite de linhas: com ou sem LIMIT, nunca voltam mais de 100 linhas (o banco tem 150).
@pytest.mark.parametrize("sql", [
    "SELECT * FROM tickets",
    "SELECT * FROM tickets LIMIT 5000",
])
def test_limite_de_100_linhas(conexao, sql):
    linhas = conexao.execute(conferir_consulta(sql, conexao)).fetchall()
    assert len(linhas) == LIMITE_LINHAS


# 2. As 26 consultas de referência das perguntas de avaliação precisam passar:
#    se o guardrail recusasse uma delas, o agente nunca acertaria aquela pergunta.
CONSULTAS_REFERENCIA = [
    (p["id"], p["sql_referencia"])
    for p in json.loads(PERGUNTAS.read_text(encoding="utf-8"))
    if p["sql_referencia"]
]


@pytest.mark.parametrize("id_pergunta, sql", CONSULTAS_REFERENCIA)
def test_consultas_de_referencia_passam(conexao, id_pergunta, sql):
    conexao.execute(conferir_consulta(sql, conexao)).fetchall()


# 3. Mais de um comando (conferência 1).
@pytest.mark.parametrize("sql", [
    "SELECT * FROM tickets; DELETE FROM tickets",
    "SELECT * FROM tickets; SELECT * FROM outra",
])
def test_mais_de_um_comando_e_recusado(conexao, sql):
    with pytest.raises(ConsultaRecusada, match="mais de um comando"):
        conferir_consulta(sql, conexao)


# 4. Não começa com SELECT ou WITH (conferência 2).
@pytest.mark.parametrize("sql", [
    "DELETE FROM tickets",
    "UPDATE tickets SET prioridade = 'alta'",
    "DROP TABLE tickets",
    "PRAGMA table_info(tickets)",
    "ATTACH DATABASE 'outro.db' AS outro",
])
def test_comando_que_nao_e_select_e_recusado(conexao, sql):
    with pytest.raises(ConsultaRecusada, match="Só são permitidas"):
        conferir_consulta(sql, conexao)


# 5. Tabela fora da lista (conferência 3, autorizador): começa com SELECT, mas lê o que não pode.
@pytest.mark.parametrize("sql", [
    "SELECT * FROM outra",
    "SELECT name FROM sqlite_master",
    "SELECT * FROM pragma_table_info('tickets')",   # PRAGMA disfarçado de SELECT
    "SELECT t.tema FROM tickets t JOIN outra o ON 1 = 1",
])
def test_tabela_fora_da_lista_e_recusada(conexao, sql):
    with pytest.raises(ConsultaRecusada, match="não é permitida"):
        conferir_consulta(sql, conexao)


# 6. Ação proibida escondida atrás de um WITH (conferência 3, autorizador):
#    passa pela conferência 2 (começa com WITH), então só o autorizador pega.
@pytest.mark.parametrize("sql", [
    "WITH x AS (SELECT 1) DELETE FROM tickets",
    "WITH x AS (SELECT 1) UPDATE tickets SET prioridade = 'alta'",
])
def test_acao_proibida_depois_de_with_e_recusada(conexao, sql):
    with pytest.raises(ConsultaRecusada, match="ação proibida"):
        conferir_consulta(sql, conexao)


# 7. Consulta vazia (o LLM não devolveu nada).
@pytest.mark.parametrize("sql", ["", "   ", ";", None])
def test_consulta_vazia_e_recusada(conexao, sql):
    with pytest.raises(ConsultaRecusada):
        conferir_consulta(sql, conexao)


# 8. Segunda camada: mesmo sem o guardrail, a conexão só de leitura recusa escrita.
def test_conexao_so_leitura_recusa_escrita(conexao):
    with pytest.raises(sqlite3.OperationalError, match="readonly"):
        conexao.execute("DELETE FROM tickets")
