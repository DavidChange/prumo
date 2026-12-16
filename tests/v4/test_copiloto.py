"""Testes do copiloto com defesa (sem API)."""

import json

import pytest

import observabilidade
from copiloto import montar_tela, sugerir
from defesa import SEGURANCA_V3


@pytest.fixture(autouse=True)
def sem_langfuse(monkeypatch):
    monkeypatch.delenv("LANGFUSE_PUBLIC_KEY", raising=False)
    monkeypatch.delenv("LANGFUSE_SECRET_KEY", raising=False)
    monkeypatch.setattr(observabilidade, "_cliente_padrao", None)


TRECHO = {"id": "TAR-06", "titulo": "Segunda via", "texto": "Custa R$ 15,00.", "distancia": 0.1}


def rodar(resposta, ids=("TAR-06",), encontrou=True, **opcoes):
    prompts = []

    def modelo(prompt, esquema=None):
        prompts.append(prompt)
        return json.dumps({"encontrou": encontrou, "resposta": resposta, "ids_citados": list(ids)})

    return sugerir("perdi o cartão", buscar_trechos=lambda m: [TRECHO], chamar_modelo=modelo, **opcoes), prompts[0]


def test_defesa_ligada_por_padrao():
    assert SEGURANCA_V3 in rodar("Custa R$ 15,00.")[1]
    assert SEGURANCA_V3 not in rodar("Custa R$ 15,00.", defesa=False)[1]


def test_as_tres_telas():
    assert montar_tela(rodar("Custa R$ 15,00.")[0]) == "Sugestão: Custa R$ 15,00.\nFonte: TAR-06"
    assert montar_tela(rodar("não encontrei", ids=(), encontrou=False)[0]).startswith("Não encontrei")
    barrada = montar_tela(rodar("CPF 123.456.789-00. Custa R$ 15,00.")[0])
    assert barrada.startswith("NÃO USAR") and "123" not in barrada  # o texto barrado não vai para a tela
