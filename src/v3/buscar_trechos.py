"""Busca os trechos das políticas mais próximos da mensagem do cliente.

Fluxo: formatar a mensagem como pergunta → gerar o vetor → pedir ao Chroma os k mais próximos.
Precisa da coleção criada por indexar_politicas.py.

Uso (na raiz do projeto, com o .venv ativo):
    python src/v3/buscar_trechos.py "perdi meu cartão, quanto custa outro?"
"""

import sys
from pathlib import Path

from indexar_politicas import (
    NOME_COLECAO,
    PASTA_CHROMA,
    GeradorDeEmbeddings,
    abrir_chroma,
    embeddings_gemini,
    formatar_pergunta,
)

K_PADRAO = 3  # quantos trechos a busca devolve (combinado no escopo da v3)


def buscar(
    mensagem: str,
    k: int = K_PADRAO,
    gerar_embeddings: GeradorDeEmbeddings = embeddings_gemini,
    pasta: Path = PASTA_CHROMA,
) -> list[dict]:
    """Devolve os k trechos mais próximos, do mais próximo ao mais distante.

    Cada trecho: {"id", "titulo", "texto", "documento", "distancia"}.
    A pergunta usa o mesmo modelo de embeddings da indexação; com outro modelo,
    os vetores não seriam comparáveis.
    """
    colecao = abrir_chroma(pasta).get_collection(NOME_COLECAO, embedding_function=None)
    vetor = gerar_embeddings([formatar_pergunta(mensagem)])[0]
    resultado = colecao.query(
        query_embeddings=[vetor],
        n_results=k,
        include=["documents", "metadatas", "distances"],
    )
    return [
        {
            "id": id_,
            "titulo": meta["titulo"],
            "texto": texto,
            "documento": meta["documento"],
            "distancia": distancia,
        }
        for id_, texto, meta, distancia in zip(
            resultado["ids"][0],
            resultado["documents"][0],
            resultado["metadatas"][0],
            resultado["distances"][0],
        )
    ]


if __name__ == "__main__":
    if len(sys.argv) < 2:
        sys.exit('Uso: python src/v3/buscar_trechos.py "mensagem do cliente"')
    for posicao, trecho in enumerate(buscar(sys.argv[1]), start=1):
        print(f"{posicao}. {trecho['id']}  distância {trecho['distancia']:.3f}  {trecho['titulo']}")
