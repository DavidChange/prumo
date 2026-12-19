"""Testes do agente da v2 no Postgres, com modelo e banco de mentira."""

import json

import psycopg
import pytest

from agente import CONTEXTO_BANCO, MAX_TENTATIVAS, perguntar
from agente_postgres import CONTEXTO_POSTGRES, PROMPT_GERAR_POSTGRES, TROCAS, construir_agente_postgres, trocar


class ModeloDeMentira:
    def __init__(self, *respostas):
        self.respostas, self.prompts = list(respostas), []

    def __call__(self, prompt, esquema=None):
        self.prompts.append(prompt)
        return self.respostas.pop(0)


def sql(consulta):
    return json.dumps({"sql": consulta})


def banco_de_mentira(_sql):
    return ["total"], [(53,)]


def test_prompt_so_muda_nas_trocas_combinadas():
    desfeito = CONTEXTO_POSTGRES
    for antes, depois in TROCAS:
        desfeito = desfeito.replace(depois, antes)
    assert desfeito == CONTEXTO_BANCO
    assert "SQLite" not in CONTEXTO_POSTGRES + PROMPT_GERAR_POSTGRES
    assert "julianday" not in CONTEXTO_POSTGRES


def test_trocar_para_se_o_prompt_da_v2_mudar():
    with pytest.raises(RuntimeError, match="mudou"):
        trocar("outro texto", TROCAS)


def test_caminho_feliz_com_2_chamadas():
    modelo = ModeloDeMentira(sql("SELECT COUNT(*) FROM tickets"), "São 53 tickets.")
    estado = perguntar(construir_agente_postgres(modelo, banco_de_mentira), "quantos?", "c1")
    assert estado["resposta"] == "São 53 tickets."
    assert estado["resultado"] == [(53,)]
    assert len(modelo.prompts) == 2


def test_consulta_recusada_volta_para_o_modelo_com_o_motivo():
    modelo = ModeloDeMentira(sql("SELECT * FROM trechos"), sql("SELECT COUNT(*) FROM tickets"), "São 53.")
    estado = perguntar(construir_agente_postgres(modelo, banco_de_mentira), "quantos?", "c1")
    assert "trechos não é permitida" in modelo.prompts[1]
    assert estado["resposta"] == "São 53."


def test_erro_de_sql_volta_para_o_modelo():
    tentativas = []

    def banco(consulta):
        tentativas.append(consulta)
        if len(tentativas) == 1:
            raise psycopg.errors.UndefinedColumn("column x does not exist")
        return ["total"], [(53,)]

    modelo = ModeloDeMentira(sql("SELECT x FROM tickets"), sql("SELECT COUNT(*) FROM tickets"), "São 53.")
    perguntar(construir_agente_postgres(modelo, banco), "quantos?", "c1")
    assert "column x does not exist" in modelo.prompts[1]


def test_banco_fora_do_ar_nao_gasta_novas_tentativas():
    def banco(_consulta):
        raise psycopg.OperationalError("caiu")

    modelo = ModeloDeMentira(*[sql("SELECT COUNT(*) FROM tickets")] * 3)
    with pytest.raises(psycopg.OperationalError):
        perguntar(construir_agente_postgres(modelo, banco), "quantos?", "c1")
    assert len(modelo.prompts) == 1


def test_desiste_na_terceira_falha():
    modelo = ModeloDeMentira(*[sql("DROP TABLE tickets")] * MAX_TENTATIVAS)
    estado = perguntar(construir_agente_postgres(modelo, banco_de_mentira), "apague", "c1")
    assert estado["resposta"] == "Não consegui responder depois de 3 tentativas."
    assert estado["resultado"] is None


def test_recusa_e_memoria_da_conversa():
    modelo = ModeloDeMentira(json.dumps({"recusa": "não há nota de satisfação"}),
                             sql("SELECT COUNT(*) FROM tickets"), "São 53.", json.dumps({"recusa": "x"}))
    agente = construir_agente_postgres(modelo, banco_de_mentira)
    assert "não há nota" in perguntar(agente, "qual a nota?", "c1")["resposta"]
    perguntar(agente, "e quantos?", "c1")
    assert "qual a nota?" in modelo.prompts[1]      # mesma conversa: lembra
    perguntar(agente, "oi", "c2")
    assert "qual a nota?" not in modelo.prompts[3]  # outra conversa: não lembra
