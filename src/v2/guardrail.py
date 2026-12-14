"""Guardrail da v2: confere a consulta SQL gerada pelo LLM antes de executá-la.

Três conferências no texto e uma feita pelo próprio SQLite:
1. Um comando só (um ";" no final é aceito).
2. Começa com SELECT ou WITH.
3. Autorizador do SQLite: antes de ler qualquer linha, o SQLite mostra cada ação
   e cada tabela da consulta; só a leitura de tickets e parametros é liberada.
4. Limite de linhas: a consulta aprovada é embrulhada em SELECT * FROM (...) LIMIT 100.

Por cima de tudo, a conexão é aberta só para leitura (abrir_conexao_leitura).
"""

import sqlite3

TABELAS_PERMITIDAS = {"tickets", "parametros"}
LIMITE_LINHAS = 100


class ConsultaRecusada(Exception):
    """A consulta não pode ser executada. A mensagem diz o motivo (volta para o LLM)."""


def abrir_conexao_leitura(caminho_banco: str) -> sqlite3.Connection:
    """Abre o banco só para leitura: mesmo que o guardrail falhe, o SQLite recusa escrita."""
    return sqlite3.connect(f"file:{caminho_banco}?mode=ro", uri=True)


def conferir_texto(sql: str) -> str:
    """Conferências 1 e 2. Devolve a consulta limpa (sem o ";" do final)."""
    # Tira espaços e os ";" do final. Se ainda sobrar ";", há mais de um comando.
    limpa = (sql or "").strip().rstrip(";").strip()
    if not limpa:
        raise ConsultaRecusada("A consulta está vazia.")
    if ";" in limpa:
        raise ConsultaRecusada("A consulta tem mais de um comando. Envie um só SELECT.")

    primeira_palavra = limpa.split()[0].upper()
    if primeira_palavra not in ("SELECT", "WITH"):
        raise ConsultaRecusada(
            f"A consulta começa com {primeira_palavra}. Só são permitidas consultas "
            "que começam com SELECT ou WITH."
        )

    return limpa


def conferir_no_sqlite(sql: str, conexao: sqlite3.Connection) -> None:
    """Conferência 3: o autorizador do SQLite olha cada ação da consulta.

    EXPLAIN faz o SQLite preparar a consulta (e chamar o autorizador) sem ler os dados.
    """
    motivos = []

    def autorizador(acao, arg1, arg2, banco, origem):
        if acao == sqlite3.SQLITE_SELECT:
            return sqlite3.SQLITE_OK
        if acao == sqlite3.SQLITE_READ:  # arg1 = tabela, arg2 = coluna
            if arg1 in TABELAS_PERMITIDAS:
                return sqlite3.SQLITE_OK
            motivos.append(f"a tabela {arg1} não é permitida")
            return sqlite3.SQLITE_DENY
        if acao in (sqlite3.SQLITE_FUNCTION, sqlite3.SQLITE_RECURSIVE):  # COUNT, LAG, date...
            return sqlite3.SQLITE_OK
        motivos.append(f"ação proibida (código {acao} do SQLite)")
        return sqlite3.SQLITE_DENY

    conexao.set_authorizer(autorizador)
    try:
        conexao.execute("EXPLAIN " + sql)
    except sqlite3.DatabaseError as erro:
        if motivos:
            raise ConsultaRecusada(
                "Consulta recusada: " + "; ".join(sorted(set(motivos)))
                + f". Só é permitido ler as tabelas {sorted(TABELAS_PERMITIDAS)}."
            ) from erro
        # Erro comum de SQL (coluna inexistente, sintaxe): sobe como está, para o loop de revisão.
        raise
    finally:
        conexao.set_authorizer(None)  # tira o autorizador (None exige Python 3.11 ou mais novo)


def embrulhar_com_limite(sql: str) -> str:
    """Conferência 4: embrulhar em vez de procurar LIMIT no texto vale também para um LIMIT 5000.

    As quebras de linha evitam que um comentário "--" no fim da consulta engula o ")".
    """
    return f"SELECT * FROM (\n{sql}\n) LIMIT {LIMITE_LINHAS}"


def conferir_consulta(sql: str, conexao: sqlite3.Connection) -> str:
    """Passa pelas 4 conferências. Devolve a consulta pronta para executar ou dá ConsultaRecusada."""
    limpa = conferir_texto(sql)
    conferir_no_sqlite(limpa, conexao)
    return embrulhar_com_limite(limpa)
