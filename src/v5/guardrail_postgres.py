"""Guardrail da v2 no Postgres: confere a consulta escrita pelo modelo antes de executá-la.

No SQLite, o próprio banco mostrava cada tabela lida (autorizador). O Postgres não tem isso, então
a consulta é lida pelo pglast, que usa o analisador do próprio Postgres. As camadas:

1. Um comando só, e ele é um SELECT (ou WITH ... SELECT), sem escrita escondida.
2. Só as tabelas tickets e parametros, e só funções da lista.
3. No máximo 100 linhas.
4. Um usuário do banco que só lê essas duas tabelas, transação só de leitura e 5 segundos por
   consulta. Esta camada vale mesmo que as três primeiras falhem.
"""

import psycopg
from pglast import ast, parse_sql
from pglast.parser import ParseError
from pglast.visitors import Visitor

from banco import conectar, endereco_do_leitor, linhas_simples
from guardrail import LIMITE_LINHAS, TABELAS_PERMITIDAS, ConsultaRecusada

SEGUNDOS_POR_CONSULTA = 5

# Lista do que pode, e não do que não pode: query_to_xml, pg_sleep e set_config são funções comuns
# para o Postgres, e a primeira executa outra consulta que vem dentro de um texto.
FUNCOES_PERMITIDAS = {
    # contas e agrupamentos
    "count", "sum", "avg", "min", "max", "round", "abs", "ceil", "ceiling", "floor", "trunc", "mod",
    "bool_or", "bool_and", "string_agg", "array_agg",
    # janelas
    "row_number", "rank", "dense_rank", "lag", "lead", "first_value", "last_value", "ntile",
    # datas
    "extract", "date_part", "date_trunc", "to_char", "to_date", "to_timestamp", "age", "date",
    "make_date", "make_interval", "justify_hours", "justify_days", "timezone", "generate_series",
    # textos
    "lower", "upper", "trim", "btrim", "ltrim", "rtrim", "length", "left", "right", "substring", "substr",
    "replace", "split_part", "concat", "concat_ws",
}


class _Conferente(Visitor):
    """Passa por cada parte da consulta e junta os motivos de recusa."""

    def __init__(self):
        self.motivos, self.tabelas, self.apelidos = set(), set(), set()

    def visit(self, _ancestrais, no):
        tipo = type(no).__name__
        if tipo.endswith("Stmt") and tipo not in ("SelectStmt", "RawStmt"):
            self.motivos.add("só SELECT é permitido")

    def visit_SelectStmt(self, _ancestrais, no):
        if no.intoClause or no.lockingClause:
            self.motivos.add("só leitura é permitida")

    def visit_CommonTableExpr(self, _ancestrais, no):
        # um apelido "pg_user" esconderia a tabela interna de mesmo nome
        if no.ctename.startswith("pg_"):
            self.motivos.add(f"o nome {no.ctename} não é permitido")
        self.apelidos.add(no.ctename)

    def visit_RangeVar(self, _ancestrais, no):
        self.tabelas.add(f"{no.schemaname}.{no.relname}" if no.schemaname else no.relname)

    def visit_FuncCall(self, _ancestrais, no):
        nome = [parte.sval for parte in no.funcname]
        # o analisador escreve EXTRACT e TRIM como pg_catalog.extract e pg_catalog.btrim
        if nome[-1] not in FUNCOES_PERMITIDAS or nome[:-1] not in ([], ["pg_catalog"]):
            self.motivos.add(f"a função {'.'.join(nome)} não é permitida")

    def visit_SQLValueFunction(self, _ancestrais, no):
        self.motivos.add("funções como CURRENT_DATE e CURRENT_USER não são permitidas "
                         "(use a data de corte da tabela parametros)")


def conferir_consulta(consulta: str) -> str:
    """Devolve a consulta pronta para executar, ou levanta ConsultaRecusada com o motivo."""
    try:
        comandos = parse_sql(consulta or "")
    except ParseError as erro:
        raise ConsultaRecusada(f"Erro de sintaxe: {erro.args[0]}") from erro
    if len(comandos) != 1:
        raise ConsultaRecusada("A consulta está vazia." if not comandos
                               else "A consulta tem mais de um comando. Envie um só SELECT.")
    if not isinstance(comandos[0].stmt, ast.SelectStmt):
        raise ConsultaRecusada("Só são permitidas consultas que começam com SELECT ou WITH.")

    conferente = _Conferente()
    conferente(comandos)
    motivos = conferente.motivos | {
        f"a tabela {tabela} não é permitida"
        for tabela in conferente.tabelas - TABELAS_PERMITIDAS - conferente.apelidos}
    if motivos:
        raise ConsultaRecusada(f"Consulta recusada: {'; '.join(sorted(motivos))}. "
                               f"Só é permitido ler as tabelas {sorted(TABELAS_PERMITIDAS)}.")
    limpa = consulta.strip().rstrip(";").strip()
    return f"SELECT * FROM (\n{limpa}\n) AS consulta LIMIT {LIMITE_LINHAS}"


def consultar(sql_pronta: str, conexao: psycopg.Connection | None = None) -> tuple[list[str], list[tuple]]:
    """Executa com o usuário leitor. Devolve (colunas, linhas), com os tipos que a v2 conhece."""
    if conexao is None:
        with conectar(endereco_do_leitor()) as nova:
            return consultar(sql_pronta, nova)
    with conexao.transaction():
        conexao.execute("SET TRANSACTION READ ONLY")
        conexao.execute(f"SET LOCAL statement_timeout = '{SEGUNDOS_POR_CONSULTA}s'")
        cursor = conexao.execute(sql_pronta)
        return [c.name for c in cursor.description], linhas_simples(cursor.fetchall())
