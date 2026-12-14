"""Testes da indexação e da busca (sem API).

O Gemini é trocado por embeddings de mentira: cada texto vira a contagem de 4 palavras
(pix, golpe, engano, saque). Assim as distâncias podem ser calculadas à mão.
"""

import re
from types import SimpleNamespace

import pytest
from google.genai import types

from buscar_trechos import buscar
from indexar_politicas import embeddings_gemini, formatar_documento, formatar_pergunta, indexar

VOCABULARIO = ["pix", "golpe", "engano", "saque"]


def embeddings_de_mentira(textos):
    vetores = []
    for texto in textos:
        palavras = re.findall(r"[a-zà-ú]+", texto.lower())
        vetores.append([float(palavras.count(p)) for p in VOCABULARIO])
    return vetores


TRECHOS = [
    {"id": "TST-01", "titulo": "Item A", "texto": "pix golpe", "documento": "teste.md"},
    {"id": "TST-02", "titulo": "Item B", "texto": "pix engano", "documento": "teste.md"},
    {"id": "TST-03", "titulo": "Item C", "texto": "saque", "documento": "teste.md"},
]


@pytest.fixture
def pasta_indexada(tmp_path):
    indexar(TRECHOS, gerar_embeddings=embeddings_de_mentira, pasta=tmp_path)
    return tmp_path


# ------------------------------------------------------------------------------
# Indexação
# ------------------------------------------------------------------------------
def test_indexar_grava_todos_os_trechos(tmp_path):
    assert indexar(TRECHOS, gerar_embeddings=embeddings_de_mentira, pasta=tmp_path) == 3


def test_reindexar_nao_duplica(pasta_indexada):
    assert indexar(TRECHOS, gerar_embeddings=embeddings_de_mentira, pasta=pasta_indexada) == 3


# ------------------------------------------------------------------------------
# Busca: ordem e distâncias calculadas à mão
# pergunta "pix golpe" = (1, 1, 0, 0)
#   TST-01 (1, 1, 0, 0): cosseno 1   → distância 0
#   TST-02 (1, 0, 1, 0): cosseno 1/2 → distância 0,5
#   TST-03 (0, 0, 0, 1): cosseno 0   → distância 1
# ------------------------------------------------------------------------------
def test_busca_devolve_3_trechos_na_ordem_certa(pasta_indexada):
    achados = buscar("pix golpe", gerar_embeddings=embeddings_de_mentira, pasta=pasta_indexada)
    assert [t["id"] for t in achados] == ["TST-01", "TST-02", "TST-03"]


def test_distancias_batem_com_a_conta_a_mao(pasta_indexada):
    achados = buscar("pix golpe", gerar_embeddings=embeddings_de_mentira, pasta=pasta_indexada)
    assert [t["distancia"] for t in achados] == pytest.approx([0.0, 0.5, 1.0], abs=1e-3)


def test_busca_respeita_k(pasta_indexada):
    achados = buscar("pix golpe", k=2, gerar_embeddings=embeddings_de_mentira, pasta=pasta_indexada)
    assert len(achados) == 2


def test_busca_devolve_titulo_texto_e_documento(pasta_indexada):
    primeiro = buscar("pix golpe", gerar_embeddings=embeddings_de_mentira, pasta=pasta_indexada)[0]
    assert primeiro == {
        "id": "TST-01",
        "titulo": "Item A",
        "texto": "pix golpe",
        "documento": "teste.md",
        "distancia": pytest.approx(0.0, abs=1e-3),
    }


# ------------------------------------------------------------------------------
# Formatos de texto do gemini-embedding-2
# ------------------------------------------------------------------------------
def test_formatos_de_documento_e_pergunta():
    assert formatar_documento(TRECHOS[0]) == "title: Item A | text: pix golpe"
    assert formatar_pergunta("oi") == "task: question answering | query: oi"


# ------------------------------------------------------------------------------
# embeddings_gemini com um cliente de mentira (sem chamar a API)
# ------------------------------------------------------------------------------
class ClienteDeMentira:
    """Imita cliente.models.embed_content e guarda cada chamada recebida."""

    def __init__(self, vetores_por_chamada=None):
        self.chamadas = []
        self.vetores_por_chamada = vetores_por_chamada  # None = um vetor por texto
        self.models = self

    def embed_content(self, model, contents):
        self.chamadas.append({"model": model, "contents": contents})
        quantidade = self.vetores_por_chamada or len(contents)
        return SimpleNamespace(embeddings=[SimpleNamespace(values=[float(i)]) for i in range(quantidade)])


def test_cada_texto_vai_no_seu_proprio_content():
    cliente = ClienteDeMentira()
    embeddings_gemini(["a", "b", "c"], cliente=cliente)
    chamada = cliente.chamadas[0]
    assert chamada["model"] == "gemini-embedding-2"
    assert all(isinstance(c, types.Content) for c in chamada["contents"])
    assert [c.parts[0].text for c in chamada["contents"]] == ["a", "b", "c"]


def test_erro_se_a_api_devolver_menos_vetores_que_textos():
    cliente = ClienteDeMentira(vetores_por_chamada=1)  # imita o vetor somado
    with pytest.raises(ValueError, match="Pedi 3 vetores e recebi 1"):
        embeddings_gemini(["a", "b", "c"], cliente=cliente)


def test_textos_vao_em_lotes_de_20():
    cliente = ClienteDeMentira()
    vetores = embeddings_gemini([f"t{i}" for i in range(45)], cliente=cliente)
    assert [len(c["contents"]) for c in cliente.chamadas] == [20, 20, 5]
    assert len(vetores) == 45
