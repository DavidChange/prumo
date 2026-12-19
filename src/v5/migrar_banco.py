"""Copia os dados da v0 (SQLite) e da v3 (Chroma) para o Postgres da v5.

As tabelas são recriadas do zero numa transação só: rodar duas vezes não duplica nada, e um
erro no meio deixa o banco como estava. O SQLite e o Chroma só são lidos.

Uso (na raiz do projeto, com o Postgres no ar):
    python src/v5/migrar_banco.py
"""

import sqlite3
import sys
from datetime import datetime
from pathlib import Path

import psycopg
from psycopg import sql

RAIZ_PROJETO = Path(__file__).resolve().parent.parent.parent
sys.path.insert(0, str(RAIZ_PROJETO / "src" / "v3"))

from banco import (
    DIMENSOES,
    SQL_CRIAR_PARAMETROS,
    SQL_CRIAR_TICKETS,
    SQL_CRIAR_TRECHOS,
    SQL_CRIAR_USO,
    USUARIO_LEITOR,
    conectar,
    endereco_do_leitor,
)
from indexar_politicas import NOME_COLECAO, PASTA_CHROMA, abrir_chroma

CAMINHO_SQLITE = RAIZ_PROJETO / "data" / "prumo.db"
FORMATO_DATA = "%Y-%m-%d %H:%M:%S"
COLUNAS_TICKETS = ["ticket_id", "cliente_id", "tema", "canal", "prioridade", "status",
                   "data_abertura", "data_resolucao"]


# ==============================================================================
# PASSO 1: Ler a origem
# ==============================================================================
def ler_sqlite(caminho: Path = CAMINHO_SQLITE) -> tuple[list[tuple], list[tuple]]:
    """Devolve (tickets, parametros), com as datas ainda em texto."""
    conexao = sqlite3.connect(f"file:{caminho}?mode=ro", uri=True)
    try:
        tickets = conexao.execute(
            f"SELECT {', '.join(COLUNAS_TICKETS)} FROM tickets ORDER BY ticket_id").fetchall()
        parametros = conexao.execute("SELECT nome, valor FROM parametros ORDER BY nome").fetchall()
    finally:
        conexao.close()
    return tickets, parametros


def ler_chroma(pasta: Path = PASTA_CHROMA) -> list[dict]:
    """Devolve os trechos com os vetores que já estão no Chroma. Não chama a API."""
    colecao = abrir_chroma(pasta).get_collection(NOME_COLECAO, embedding_function=None)
    dados = colecao.get(include=["documents", "metadatas", "embeddings"])
    trechos = [
        {"id": id_, "titulo": meta["titulo"], "texto": texto, "documento": meta["documento"],
         "vetor": [float(n) for n in vetor]}
        for id_, texto, meta, vetor in zip(
            dados["ids"], dados["documents"], dados["metadatas"], dados["embeddings"])
    ]
    return sorted(trechos, key=lambda t: t["id"])


def para_data(texto: str | None) -> datetime | None:
    """Uma data em outro formato dá erro aqui, em vez de entrar errada no banco."""
    return datetime.strptime(texto, FORMATO_DATA) if texto else None


def vetor_em_texto(vetor: list[float]) -> str:
    """O formato que o pgvector lê: [0.1,0.2,...]"""
    return "[" + ",".join(repr(float(n)) for n in vetor) + "]"


# ==============================================================================
# PASSO 2: Gravar no Postgres
# ==============================================================================
def gravar_tickets(conexao: psycopg.Connection, tickets: list[tuple], parametros: list[tuple]) -> None:
    conexao.execute("DROP TABLE IF EXISTS tickets")
    conexao.execute("DROP TABLE IF EXISTS parametros")
    conexao.execute(SQL_CRIAR_TICKETS)
    conexao.execute(SQL_CRIAR_PARAMETROS)
    with conexao.cursor() as cursor:
        cursor.executemany(
            f"INSERT INTO tickets ({', '.join(COLUNAS_TICKETS)}) VALUES (%s, %s, %s, %s, %s, %s, %s, %s)",
            [(*t[:6], para_data(t[6]), para_data(t[7])) for t in tickets],
        )
        cursor.executemany("INSERT INTO parametros (nome, valor) VALUES (%s, %s)",
                           [(nome, para_data(valor)) for nome, valor in parametros])


def gravar_trechos(conexao: psycopg.Connection, trechos: list[dict], dimensoes: int = DIMENSOES) -> None:
    conexao.execute("CREATE EXTENSION IF NOT EXISTS vector")
    conexao.execute("DROP TABLE IF EXISTS trechos")
    conexao.execute(SQL_CRIAR_TRECHOS.format(dimensoes=int(dimensoes)))
    with conexao.cursor() as cursor:
        cursor.executemany(
            "INSERT INTO trechos (id, titulo, texto, documento, vetor) VALUES (%s, %s, %s, %s, %s::vector)",
            [(t["id"], t["titulo"], t["texto"], t["documento"], vetor_em_texto(t["vetor"])) for t in trechos],
        )


def criar_leitor(conexao: psycopg.Connection, endereco: str) -> None:
    """Cria (ou atualiza) o usuário que só lê tickets e parametros, com a senha do endereço dele."""
    dados = psycopg.conninfo.conninfo_to_dict(endereco)
    if dados.get("user") != USUARIO_LEITOR or not dados.get("password"):
        raise ValueError(f"DATABASE_URL_LEITOR precisa usar o usuário {USUARIO_LEITOR} e ter senha.")
    existe = conexao.execute("SELECT 1 FROM pg_roles WHERE rolname = %s", (USUARIO_LEITOR,)).fetchone()
    leitor = sql.Identifier(USUARIO_LEITOR)
    conexao.execute(sql.SQL("{} ROLE {} LOGIN PASSWORD {}").format(
        sql.SQL("ALTER" if existe else "CREATE"), leitor, sql.Literal(dados["password"])))
    conexao.execute(sql.SQL("ALTER ROLE {} SET default_transaction_read_only = on").format(leitor))
    conexao.execute(sql.SQL("GRANT SELECT ON tickets, parametros TO {}").format(leitor))


def main() -> None:
    tickets, parametros = ler_sqlite()
    trechos = ler_chroma()
    with conectar() as conexao:
        gravar_tickets(conexao, tickets, parametros)
        gravar_trechos(conexao, trechos)
        conexao.execute(SQL_CRIAR_USO)
        criar_leitor(conexao, endereco_do_leitor())
    print(f"Copiados para o Postgres: {len(tickets)} tickets, {len(parametros)} parâmetro(s) "
          f"e {len(trechos)} trechos com os vetores do Chroma.")


if __name__ == "__main__":
    main()
