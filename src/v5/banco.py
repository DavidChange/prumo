"""Conexão com o Postgres da v5, tabelas e conversão de tipos.

O endereço vem de DATABASE_URL (.env). Sem ela, usa o Postgres local do docker-compose.yml.
"""

import os
from datetime import date, datetime
from decimal import Decimal
from pathlib import Path

import psycopg
from dotenv import load_dotenv

RAIZ_PROJETO = Path(__file__).resolve().parent.parent.parent
load_dotenv(RAIZ_PROJETO / ".env")

ENDERECO_LOCAL = "postgresql://prumo:prumo_local@127.0.0.1:5432/prumo"
# Usuário que só lê tickets e parametros: é com ele que as consultas escritas pelo modelo rodam.
USUARIO_LEITOR = "prumo_leitor"
ENDERECO_LOCAL_LEITOR = f"postgresql://{USUARIO_LEITOR}:leitor_local@127.0.0.1:5432/prumo"
DIMENSOES = 3072  # tamanho do vetor do gemini-embedding-2

# ==============================================================================
# PASSO 1: Tabelas (as mesmas colunas do SQLite, agora com datas de verdade)
# ==============================================================================
SQL_CRIAR_TICKETS = """
CREATE TABLE tickets (
    ticket_id TEXT PRIMARY KEY,
    cliente_id TEXT NOT NULL,
    tema TEXT NOT NULL,
    canal TEXT NOT NULL,
    prioridade TEXT NOT NULL,
    status TEXT NOT NULL,
    data_abertura TIMESTAMP NOT NULL,
    data_resolucao TIMESTAMP
)
"""

SQL_CRIAR_PARAMETROS = """
CREATE TABLE parametros (
    nome TEXT PRIMARY KEY,
    valor TIMESTAMP NOT NULL
)
"""

# Sem índice vetorial: com 40 trechos, o Postgres compara todos, e a busca é exata.
SQL_CRIAR_TRECHOS = """
CREATE TABLE trechos (
    id TEXT PRIMARY KEY,
    titulo TEXT NOT NULL,
    texto TEXT NOT NULL,
    documento TEXT NOT NULL,
    vetor vector({dimensoes}) NOT NULL
)
"""

# Uma linha por chamada ao modelo: é o contador dos limites de uso. Não guarda a mensagem.
SQL_CRIAR_USO = """
CREATE TABLE IF NOT EXISTS uso (
    id BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    perfil TEXT NOT NULL,
    momento TIMESTAMPTZ NOT NULL DEFAULT now()
)
"""


# ==============================================================================
# PASSO 2: Conectar
# ==============================================================================
def endereco_do_banco() -> str:
    return os.environ.get("DATABASE_URL") or ENDERECO_LOCAL


def endereco_do_leitor() -> str:
    """Com DATABASE_URL definida, o leitor também precisa estar: nunca cai no usuário dono por engano."""
    leitor = os.environ.get("DATABASE_URL_LEITOR")
    if not leitor and os.environ.get("DATABASE_URL"):
        raise RuntimeError("Falta DATABASE_URL_LEITOR: a v2 não roda com o usuário dono do banco.")
    return leitor or ENDERECO_LOCAL_LEITOR


def conectar(endereco: str | None = None) -> psycopg.Connection:
    """Desiste em 10 segundos: o Neon também dorme e leva um instante para acordar.

    Usada com `with`: grava tudo no final ou, se der erro, não grava nada.
    """
    return psycopg.connect(endereco or endereco_do_banco(), connect_timeout=10)


# ==============================================================================
# PASSO 3: Converter os tipos do Postgres para os que a v2 conhece
# ==============================================================================
def valor_simples(valor):
    """Decimal vira número, e data vira texto no formato do SQLite.

    Sem isto, o avaliador da v2 marca respostas certas como erradas.
    """
    if isinstance(valor, Decimal):
        return int(valor) if valor == valor.to_integral_value() else float(valor)
    if isinstance(valor, datetime):  # antes de date: todo datetime também é date
        return valor.strftime("%Y-%m-%d %H:%M:%S")
    if isinstance(valor, date):
        return valor.isoformat()
    return valor


def linhas_simples(linhas) -> list[tuple]:
    return [tuple(valor_simples(v) for v in linha) for linha in linhas]
