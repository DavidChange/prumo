"""Indexa as políticas da Vereda no Chroma com embeddings do Gemini.

Fluxo: ler os trechos → formatar como documento → gerar os vetores → apagar e recriar a coleção.
A coleção é sempre recriada do zero: rodar duas vezes não duplica trechos.

Uso (na raiz do projeto, com o .venv ativo):
    python src/v3/indexar_politicas.py
"""

import os
from pathlib import Path
from typing import Callable

from dotenv import load_dotenv
from google import genai
from google.genai import types

from ler_politicas import ler_politicas

# ==============================================================================
# PASSO 1: Caminhos, modelo de embeddings e nome da coleção
# ==============================================================================
RAIZ_PROJETO = Path(__file__).resolve().parent.parent.parent
PASTA_CHROMA = RAIZ_PROJETO / "data" / "v3" / "chroma"  # fora do Git (.gitignore)
load_dotenv(RAIZ_PROJETO / ".env")  # coloca GEMINI_API_KEY no ambiente; a chave nunca fica no código

MODELO_EMBEDDING = "gemini-embedding-2"
NOME_COLECAO = "politicas_vereda"
TAMANHO_LOTE = 20  # quantos textos vão em cada chamada à API

# Tipo de função que transforma textos em vetores (o Gemini de verdade ou uma de mentira nos testes)
GeradorDeEmbeddings = Callable[[list[str]], list[list[float]]]


# ==============================================================================
# PASSO 2: Formatos de texto que a documentação do gemini-embedding-2 recomenda
# ==============================================================================
# O gemini-embedding-2 não usa o parâmetro task_type: o tipo de tarefa vai no próprio texto.
# Documento e pergunta têm formatos diferentes, e o mesmo formato precisa ser usado sempre.
def formatar_documento(trecho: dict) -> str:
    return f"title: {trecho['titulo']} | text: {trecho['texto']}"


def formatar_pergunta(mensagem: str) -> str:
    return f"task: question answering | query: {mensagem}"


# ==============================================================================
# PASSO 3: Gerar embeddings com o Gemini (a única função que conhece o provedor)
# ==============================================================================
def embeddings_gemini(textos: list[str], cliente=None) -> list[list[float]]:
    """Devolve um vetor por texto, na mesma ordem.

    Armadilha do gemini-embedding-2: uma lista de textos soltos em `contents` vira UM vetor
    só, a média de todos. Para receber um vetor por texto, cada texto vai dentro do seu
    próprio types.Content. Mesmo assim, a quantidade de vetores é conferida.
    """
    if cliente is None:
        cliente = genai.Client(api_key=os.environ["GEMINI_API_KEY"])
    vetores = []
    for inicio in range(0, len(textos), TAMANHO_LOTE):
        lote = textos[inicio : inicio + TAMANHO_LOTE]
        conteudos = [types.Content(parts=[types.Part(text=texto)]) for texto in lote]
        resposta = cliente.models.embed_content(model=MODELO_EMBEDDING, contents=conteudos)
        if len(resposta.embeddings) != len(lote):
            raise ValueError(
                f"Pedi {len(lote)} vetores e recebi {len(resposta.embeddings)}: "
                "os textos podem ter sido somados num vetor só."
            )
        vetores.extend(list(e.values) for e in resposta.embeddings)
    return vetores


# ==============================================================================
# PASSO 4: Abrir o Chroma (sem telemetria e sem modelo de embedding próprio)
# ==============================================================================
# O chromadb é importado dentro das funções que o usam: a API da v5 aproveita a defesa da v4,
# que passa por este arquivo, e não precisa do Chroma instalado.
def abrir_chroma(pasta: Path = PASTA_CHROMA):
    import chromadb
    from chromadb.config import Settings

    return chromadb.PersistentClient(path=str(pasta), settings=Settings(anonymized_telemetry=False))


# ==============================================================================
# PASSO 5: Indexar (apagar a coleção antiga e criar de novo)
# ==============================================================================
def indexar(
    trechos: list[dict],
    gerar_embeddings: GeradorDeEmbeddings = embeddings_gemini,
    pasta: Path = PASTA_CHROMA,
) -> int:
    """Grava os trechos no Chroma e devolve quantos ficaram na coleção."""
    from chromadb.errors import NotFoundError

    cliente = abrir_chroma(pasta)
    try:
        cliente.delete_collection(NOME_COLECAO)
    except NotFoundError:
        pass  # primeira vez: não havia coleção para apagar

    # embedding_function=None: o Chroma nunca escolhe modelo; os vetores chegam prontos.
    # space "cosine": a distância é 1 - cosseno (0 = mesma direção, 1 = sem relação).
    colecao = cliente.create_collection(
        NOME_COLECAO,
        embedding_function=None,
        configuration={"hnsw": {"space": "cosine"}},
    )
    vetores = gerar_embeddings([formatar_documento(t) for t in trechos])
    colecao.add(
        ids=[t["id"] for t in trechos],
        embeddings=vetores,
        documents=[t["texto"] for t in trechos],
        metadatas=[{"titulo": t["titulo"], "documento": t["documento"]} for t in trechos],
    )
    return colecao.count()


if __name__ == "__main__":
    quantidade = indexar(ler_politicas())
    print(f"{quantidade} trechos indexados em {PASTA_CHROMA.relative_to(RAIZ_PROJETO)}")
