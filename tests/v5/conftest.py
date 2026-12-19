"""Banco de teste: um esquema separado no Postgres local, apagado no final.

Nunca usa DATABASE_URL: um teste não pode mexer no Neon.
"""

import uuid

import psycopg
import pytest

from banco import ENDERECO_LOCAL


@pytest.fixture
def abrir_banco():
    """Devolve uma função que abre conexões no esquema de teste (confirmando de verdade)."""
    try:
        dono = psycopg.connect(ENDERECO_LOCAL, connect_timeout=2, autocommit=True)
    except psycopg.OperationalError:
        pytest.skip("Postgres local fora do ar (docker compose up -d)")
    esquema = f"teste_{uuid.uuid4().hex}"
    dono.execute(f"CREATE SCHEMA {esquema}")
    yield lambda: psycopg.connect(ENDERECO_LOCAL, options=f"-c search_path={esquema},public")
    dono.execute(f"DROP SCHEMA {esquema} CASCADE")
    dono.close()
