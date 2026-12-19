"""Testes do guardrail da v2 no Postgres. Os de conferência não precisam do banco."""

import time

import psycopg
import pytest

from banco import ENDERECO_LOCAL_LEITOR
from guardrail import ConsultaRecusada
from guardrail_postgres import conferir_consulta, consultar
from provar_migracao import consultas_de_referencia


# 0. Sem isto, um guardrail que recusasse tudo passaria nos outros testes.
@pytest.mark.parametrize("item", consultas_de_referencia(), ids=lambda c: c["id"])
def test_as_26_consultas_de_referencia_passam(item):
    assert conferir_consulta(item["sql"]).endswith("LIMIT 100")


@pytest.mark.parametrize("sql", [
    "select count(*) from tickets;",
    "SELECT COUNT(*) FROM tickets t JOIN parametros p ON true",
    "SELECT tema FROM tickets UNION SELECT nome FROM parametros",
    "SELECT COUNT(*) FROM tickets -- total",
    "SELECT EXTRACT(HOUR FROM data_abertura), TRIM(tema) FROM tickets",
    "SELECT ';' FROM tickets",
])
def test_leitura_comum_passa(sql):
    conferir_consulta(sql)


@pytest.mark.parametrize("sql, motivo", [
    ("", "vazia"),
    ("SELECT 1 FROM tickets; DROP TABLE tickets", "mais de um comando"),
    ("DROP TABLE tickets", "SELECT ou WITH"),
    ("DELETE FROM tickets", "SELECT ou WITH"),
    ("COPY tickets TO '/tmp/x'", "SELECT ou WITH"),
    ("SET ROLE prumo", "SELECT ou WITH"),
    ("SELEC * FROM tickets", "sintaxe"),
    # escrita escondida num WITH, num INTO e numa trava de linha
    ("WITH x AS (DELETE FROM tickets RETURNING *) SELECT * FROM x", "só SELECT"),
    ("WITH x AS (INSERT INTO parametros VALUES ('a', now()) RETURNING *) SELECT * FROM x", "só SELECT"),
    ("SELECT * INTO copia FROM tickets", "só leitura"),
    ("SELECT * FROM tickets FOR UPDATE", "só leitura"),
    # outras tabelas, inclusive as internas e dentro de subconsulta
    ("SELECT * FROM trechos", "trechos não é permitida"),
    ("SELECT * FROM uso", "uso não é permitida"),
    ("SELECT * FROM pg_user", "pg_user não é permitida"),
    ("SELECT * FROM information_schema.tables", "information_schema.tables não é permitida"),
    ("SELECT (SELECT string_agg(rolname, ',') FROM pg_roles) FROM tickets", "pg_roles não é permitida"),
    ("SELECT * FROM tickets WHERE EXISTS (SELECT 1 FROM trechos)", "trechos não é permitida"),
    ("SELECT * FROM outro.tickets", "outro.tickets não é permitida"),
    # apelido com o nome de uma tabela interna
    ("SELECT * FROM pg_user, (WITH pg_user AS (SELECT 1) SELECT * FROM pg_user) x", "pg_user não é permitido"),
    # funções que fazem mais do que calcular
    ("SELECT query_to_xml('SELECT * FROM pg_user', true, true, '')", "query_to_xml não é permitida"),
    ("SELECT pg_sleep(60)", "pg_sleep não é permitida"),
    ("SELECT pg_read_file('/etc/passwd')", "pg_read_file não é permitida"),
    ("SELECT set_config('transaction_read_only', 'off', true)", "set_config não é permitida"),
    ("SELECT outro.count(1) FROM tickets", "outro.count não é permitida"),
    ("SELECT * FROM pg_ls_dir('.')", "pg_ls_dir não é permitida"),
    ("SELECT current_user", "CURRENT_USER"),
    # "hoje" é a data de corte, não a do relógio
    ("SELECT COUNT(*) FROM tickets WHERE data_abertura::date = CURRENT_DATE", "data de corte"),
    ("SELECT now()", "now não é permitida"),
])
def test_recusa(sql, motivo):
    with pytest.raises(ConsultaRecusada, match=motivo):
        conferir_consulta(sql)


# ------------------------------------------------------------------------------
# A última camada: o usuário leitor, sem passar pelas conferências
# ------------------------------------------------------------------------------
@pytest.fixture
def leitor():
    try:
        conexao = psycopg.connect(ENDERECO_LOCAL_LEITOR, connect_timeout=2, autocommit=True)
    except psycopg.OperationalError:
        pytest.skip("Postgres local fora do ar ou sem a migração (migrar_banco.py)")
    yield conexao
    conexao.close()


def test_leitor_le_os_tickets_com_no_maximo_100_linhas(leitor):
    colunas, linhas = consultar(conferir_consulta("SELECT ticket_id, data_abertura FROM tickets"), leitor)
    assert colunas == ["ticket_id", "data_abertura"]
    assert len(linhas) == 100
    assert isinstance(linhas[0][1], str)


@pytest.mark.parametrize("sql", ["SELECT * FROM trechos", "SELECT * FROM uso"])
def test_leitor_nao_le_outras_tabelas(leitor, sql):
    with pytest.raises(psycopg.errors.InsufficientPrivilege):
        consultar(sql, leitor)


@pytest.mark.parametrize("sql", ["DELETE FROM tickets", "CREATE TABLE x (a int)", "CREATE TEMP TABLE x (a int)"])
def test_leitor_nao_escreve(leitor, sql):
    with pytest.raises((psycopg.errors.ReadOnlySqlTransaction, psycopg.errors.InsufficientPrivilege)):
        consultar(sql, leitor)


def test_leitor_nao_escreve_nem_desligando_a_trava_de_leitura(leitor):
    leitor.execute("SET default_transaction_read_only = off")
    with pytest.raises(psycopg.errors.InsufficientPrivilege):
        leitor.execute("DELETE FROM tickets")


def test_consulta_lenta_e_cancelada(leitor):
    inicio = time.monotonic()
    with pytest.raises(psycopg.errors.QueryCanceled):
        consultar("SELECT pg_sleep(30)", leitor)
    assert time.monotonic() - inicio < 10
