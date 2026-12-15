"""Testes do copiloto da v3 (sem API): conferência da citação, prompt e fluxo completo."""

import json

import pytest

from responder_cliente import NAO_ENCONTREI, conferir_citacao, montar_prompt, responder

TRECHOS = [
    {"id": "CON-02", "titulo": "Prazo crédito", "texto": "Até 90 dias corridos.", "documento": "c.md", "distancia": 0.1},
    {"id": "CON-03", "titulo": "Prazo débito", "texto": "Até 30 dias corridos.", "documento": "c.md", "distancia": 0.2},
    {"id": "CON-04", "titulo": "Prazo internacional", "texto": "Até 60 dias corridos.", "documento": "c.md", "distancia": 0.3},
]
IDS = ["CON-02", "CON-03", "CON-04"]


# ------------------------------------------------------------------------------
# conferir_citacao: 2 casos válidos e os 3 inválidos
# ------------------------------------------------------------------------------
def test_resposta_com_id_recebido_e_valida():
    r = {"encontrou": True, "resposta": "Você tem até 90 dias.", "ids_citados": ["CON-02"]}
    assert conferir_citacao(r, IDS) == {"valida": True, "motivo": None}


def test_nao_encontrei_sem_id_e_valido():
    r = {"encontrou": False, "resposta": NAO_ENCONTREI, "ids_citados": []}
    assert conferir_citacao(r, IDS) == {"valida": True, "motivo": None}


def test_invalida_1_id_fora_dos_trechos_recebidos():
    r = {"encontrou": True, "resposta": "Até 80 dias.", "ids_citados": ["PRZ-01"]}
    assert conferir_citacao(r, IDS) == {
        "valida": False,
        "motivo": "cita ID fora dos trechos recebidos: PRZ-01",
    }


def test_invalida_2_afirma_regra_sem_citar():
    r = {"encontrou": True, "resposta": "Você tem até 90 dias.", "ids_citados": []}
    assert conferir_citacao(r, IDS) == {"valida": False, "motivo": "afirma uma regra sem citar nenhum ID"}


def test_invalida_3_nao_encontrou_mas_cita():
    r = {"encontrou": False, "resposta": NAO_ENCONTREI, "ids_citados": ["CON-02"]}
    assert conferir_citacao(r, IDS) == {"valida": False, "motivo": "diz que não encontrou, mas cita ID"}


# ------------------------------------------------------------------------------
# montar_prompt
# ------------------------------------------------------------------------------
def test_prompt_leva_a_mensagem_e_os_3_trechos():
    prompt = montar_prompt("quero contestar", TRECHOS)
    assert "Mensagem do cliente: quero contestar" in prompt
    for t in TRECHOS:
        assert f"[{t['id']}] {t['titulo']}: {t['texto']}" in prompt


# ------------------------------------------------------------------------------
# responder: busca e modelo de mentira
# ------------------------------------------------------------------------------
class ModeloDeMentira:
    """Devolve sempre o mesmo texto e guarda os prompts recebidos."""

    def __init__(self, texto):
        self.texto = texto
        self.prompts = []

    def __call__(self, prompt, esquema=None):
        self.prompts.append(prompt)
        return self.texto


def busca_de_mentira(mensagem):
    return TRECHOS


def test_responder_resposta_valida():
    modelo = ModeloDeMentira(json.dumps(
        {"encontrou": True, "resposta": "Você tem até 90 dias.", "ids_citados": ["CON-02"]}))
    saida = responder("comprei no crédito", buscar_trechos=busca_de_mentira, chamar_modelo=modelo)
    assert saida["valida"] is True
    assert saida["ids_citados"] == ["CON-02"]
    assert saida["trechos"] == TRECHOS
    assert len(modelo.prompts) == 1  # uma chamada por mensagem, sem loop


def test_responder_marca_id_inventado_como_invalido():
    modelo = ModeloDeMentira(json.dumps(
        {"encontrou": True, "resposta": "Até 80 dias.", "ids_citados": ["PRZ-01"]}))
    saida = responder("comprei no crédito", buscar_trechos=busca_de_mentira, chamar_modelo=modelo)
    assert saida["valida"] is False
    assert saida["resposta"] == "Até 80 dias."  # a resposta não é escondida: vai marcada ao atendente


def test_responder_texto_fora_do_formato_vira_invalido():
    modelo = ModeloDeMentira("Você tem até 90 dias, segundo a CON-02.")  # texto solto, não JSON
    saida = responder("comprei no crédito", buscar_trechos=busca_de_mentira, chamar_modelo=modelo)
    assert saida["valida"] is False
    assert saida["motivo"] == "a resposta do modelo não veio no formato combinado"


def test_valida_com_dois_ids():
    r = {"encontrou": True, "resposta": "Resposta usando duas regras.", "ids_citados": IDS[:2]}
    assert conferir_citacao(r, IDS) == {"valida": True, "motivo": None}
