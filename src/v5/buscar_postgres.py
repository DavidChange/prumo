"""Busca da v3 no Postgres com pgvector: mesma entrada e mesma saída da `buscar` do Chroma."""

import psycopg

from banco import conectar
from buscar_trechos import K_PADRAO
from indexar_politicas import GeradorDeEmbeddings, embeddings_gemini, formatar_pergunta
from migrar_banco import vetor_em_texto

# <=> é a distância do cosseno (1 - cosseno), a mesma medida usada no Chroma.
# O id desempata: sem ele, dois trechos com a mesma distância poderiam trocar de ordem.
SQL_BUSCAR = """
SELECT id, titulo, texto, documento, vetor <=> %(vetor)s::vector AS distancia
FROM trechos
ORDER BY distancia, id
LIMIT %(k)s
"""


def buscar_por_vetor(conexao: psycopg.Connection, vetor: list[float], k: int = K_PADRAO) -> list[dict]:
    linhas = conexao.execute(SQL_BUSCAR, {"vetor": vetor_em_texto(vetor), "k": k}).fetchall()
    return [dict(zip(("id", "titulo", "texto", "documento", "distancia"), linha)) for linha in linhas]


def buscar_no_postgres(
    mensagem: str,
    k: int = K_PADRAO,
    gerar_embeddings: GeradorDeEmbeddings = embeddings_gemini,
    conexao: psycopg.Connection | None = None,
) -> list[dict]:
    """Devolve os k trechos mais próximos, do mais próximo ao mais distante."""
    vetor = gerar_embeddings([formatar_pergunta(mensagem)])[0]
    if conexao is not None:
        return buscar_por_vetor(conexao, vetor, k)
    with conectar() as nova:
        return buscar_por_vetor(nova, vetor, k)
