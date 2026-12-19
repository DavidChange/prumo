"""Gera a carga inicial do Postgres local, para o Docker subir já com os dados.

Na primeira vez que o banco sobe, a imagem do Postgres roda sozinha o arquivo gerado aqui. Assim,
quem clona o repositório não precisa do SQLite, do Chroma nem da API para ter os dados.
Os dados são os mesmos do migrar_banco.py. A senha do leitor é a do banco local.

Uso (na raiz do projeto, só se os dados mudarem):
    python src/v5/gerar_carga.py
"""

import gzip
from pathlib import Path

import psycopg
from psycopg import sql

from banco import (
    DIMENSOES,
    ENDERECO_LOCAL_LEITOR,
    RAIZ_PROJETO,
    SQL_CRIAR_PARAMETROS,
    SQL_CRIAR_TICKETS,
    SQL_CRIAR_TRECHOS,
    SQL_CRIAR_USO,
    USUARIO_LEITOR,
)
from migrar_banco import ler_chroma, ler_sqlite, vetor_em_texto

CAMINHO_CARGA = RAIZ_PROJETO / "data" / "v5" / "carga_inicial.sql.gz"


def inserir(tabela: str, linhas: list[tuple]) -> str:
    """Os textos saem com as aspas escapadas pelo psycopg."""
    valores = ",\n".join(f"({', '.join(sql.Literal(v).as_string(None) for v in linha)})" for linha in linhas)
    return f"INSERT INTO {tabela} VALUES\n{valores}"


def montar_carga(tickets: list[tuple], parametros: list[tuple], trechos: list[dict]) -> str:
    senha = psycopg.conninfo.conninfo_to_dict(ENDERECO_LOCAL_LEITOR)["password"]
    comandos = [
        "CREATE EXTENSION IF NOT EXISTS vector",
        SQL_CRIAR_TICKETS.strip(), inserir("tickets", tickets),
        SQL_CRIAR_PARAMETROS.strip(), inserir("parametros", parametros),
        SQL_CRIAR_TRECHOS.format(dimensoes=DIMENSOES).strip(),
        inserir("trechos", [(t["id"], t["titulo"], t["texto"], t["documento"], vetor_em_texto(t["vetor"]))
                            for t in trechos]),
        SQL_CRIAR_USO.strip(),
        f"CREATE ROLE {USUARIO_LEITOR} LOGIN PASSWORD '{senha}'",
        f"ALTER ROLE {USUARIO_LEITOR} SET default_transaction_read_only = on",
        f"GRANT SELECT ON tickets, parametros TO {USUARIO_LEITOR}",
    ]
    return ("-- Gerado por src/v5/gerar_carga.py. Dados fictícios.\n"
            "SET standard_conforming_strings = on;\n" + ";\n\n".join(comandos) + ";\n")


def main(caminho: Path = CAMINHO_CARGA) -> None:
    tickets, parametros = ler_sqlite()
    trechos = ler_chroma()
    carga = montar_carga(tickets, parametros, trechos)
    # mtime=0: gerar de novo com os mesmos dados dá exatamente o mesmo arquivo
    caminho.write_bytes(gzip.compress(carga.encode("utf-8"), mtime=0))
    print(f"Carga com {len(tickets)} tickets e {len(trechos)} trechos: {caminho.stat().st_size / 1024:.0f} KB")


if __name__ == "__main__":
    main()
