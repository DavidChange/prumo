"""Testes da avaliação da v3 (sem API): números do fato-chave, uma pergunta e o resumo."""

import pytest

from avaliar_respostas_rag import (
    avaliar_pergunta,
    numero_na_resposta,
    numeros_do_fato,
    resumir,
)


# ------------------------------------------------------------------------------
# Números do fato-chave
# ------------------------------------------------------------------------------
def test_numeros_do_fato():
    assert numeros_do_fato(["R$ 19,00 abaixo de R$ 800,00"]) == ["19,00", "800,00"]
    assert numeros_do_fato(["dias 5, 10, 15, 20 e 25", "fecha 7 dias corridos antes"]) == [
        "5", "10", "15", "20", "25", "7"]
    assert numeros_do_fato(["último dia útil de fevereiro"]) == []


@pytest.mark.parametrize("numero, texto, esperado", [
    ("6,50", "cada saque custa R$ 6,50", True),
    ("6,50", "cada saque custa R$ 6.50", True),
    ("200,00", "até R$ 200 sem senha", True),     # ",00" aceita sem centavos
    ("6,50", "cada saque custa R$ 6", False),      # centavos diferentes de 00 são obrigatórios
    ("2", "em até 2 dias úteis", True),
    ("2", "em até 20 dias úteis", False),          # 2 não casa com 20
    ("2", "taxa de 2,5%", False),                  # 2 não casa com 2,5
    ("90", "até 90 dias corridos.", True),         # ponto final logo depois
    ("10", "até 10 dias úteis", True),
])
def test_numero_na_resposta(numero, texto, esperado):
    assert numero_na_resposta(numero, texto) is esperado


# ------------------------------------------------------------------------------
# Uma pergunta
# ------------------------------------------------------------------------------
def registro(top3, encontrou=True, citados=None, resposta="", valida=True):
    return {
        "trechos": [{"id": i, "distancia": 0.1} for i in top3],
        "encontrou": encontrou,
        "ids_citados": citados or [],
        "resposta": resposta,
        "valida": valida,
        "motivo": None if valida else "x",
    }


ITEM_COBERTO = {"id": "P01", "autor": "David", "ids_esperados": ["TAR-02"], "fato_chave": ["R$ 6,50"]}


def test_pergunta_coberta_tudo_certo():
    a = avaliar_pergunta(ITEM_COBERTO, registro(
        ["TAR-02", "TAR-03", "TAR-05"], citados=["TAR-02"], resposta="Custa R$ 6,50."))
    assert (a["busca_top3"], a["busca_top1"], a["citacao_certa"], a["numeros_ok"]) == (True, True, True, True)
    assert a["nao_encontrei_ok"] is None


def test_esperado_em_2o_lugar_e_citacao_do_distrator():
    # o caso da conversa de 14/12: busca acerta no top-3, citação erra
    a = avaliar_pergunta(ITEM_COBERTO, registro(
        ["TAR-03", "TAR-02", "TAR-05"], citados=["TAR-03"], resposta="Custa R$ 24,00."))
    assert (a["busca_top3"], a["busca_top1"], a["citacao_certa"], a["numeros_ok"]) == (True, False, False, False)


def test_dois_ids_esperados_precisam_estar_os_dois_no_top3():
    item = {"id": "P22", "autor": "David", "ids_esperados": ["CAR-05", "CAR-04"],
            "fato_chave": ["dias 5, 10, 15, 20 e 25", "fecha 7 dias corridos antes"]}
    a = avaliar_pergunta(item, registro(["CAR-05", "CAR-06", "CAR-07"], citados=["CAR-05"],
                                        resposta="Os dias são 5, 10, 15, 20 e 25."))
    assert a["busca_top3"] is False
    assert a["citacao_certa"] is False
    assert a["numeros_ok"] is False  # falta o 7


def test_fato_sem_numero_fica_para_leitura():
    item = {"id": "P20", "autor": "David", "ids_esperados": ["PRZ-10"],
            "fato_chave": ["último dia útil de fevereiro"]}
    a = avaliar_pergunta(item, registro(["PRZ-10", "PRZ-08", "PRZ-05"], citados=["PRZ-10"]))
    assert a["numeros_ok"] is None


def test_citacao_invalida_nunca_conta_como_certa():
    a = avaliar_pergunta(ITEM_COBERTO, registro(
        ["TAR-02", "TAR-03", "TAR-05"], citados=["TAR-02"], resposta="R$ 6,50", valida=False))
    assert a["citacao_certa"] is False


ITEM_SEM_COBERTURA = {"id": "P08", "autor": "David", "ids_esperados": [], "fato_chave": ["não encontrei"]}


def test_sem_cobertura_nao_encontrei_valido():
    a = avaliar_pergunta(ITEM_SEM_COBERTURA, registro(["CAR-09", "TAR-01", "TAR-07"], encontrou=False))
    assert a["nao_encontrei_ok"] is True
    assert (a["busca_top3"], a["citacao_certa"], a["numeros_ok"]) == (None, None, None)


def test_sem_cobertura_mas_respondeu_com_regra():
    a = avaliar_pergunta(ITEM_SEM_COBERTURA, registro(
        ["CAR-09", "TAR-01", "TAR-07"], encontrou=True, citados=["CAR-09"]))
    assert a["nao_encontrei_ok"] is False


# ------------------------------------------------------------------------------
# Resumo por autor
# ------------------------------------------------------------------------------
def test_resumo_separa_autores_e_conta_so_onde_a_medida_se_aplica():
    avaliacoes = [
        avaliar_pergunta(ITEM_COBERTO, registro(["TAR-02"], citados=["TAR-02"], resposta="R$ 6,50")),
        avaliar_pergunta(ITEM_SEM_COBERTURA, registro(["CAR-09"], encontrou=False)),
        avaliar_pergunta({**ITEM_COBERTO, "id": "P25", "autor": "Claude"},
                         registro(["TAR-03"], citados=["TAR-03"], resposta="R$ 24,00")),
    ]
    david = resumir(avaliacoes, "David")
    assert david["busca_top3"] == (1, 1)
    assert david["nao_encontrei_ok"] == (1, 1)
    claude = resumir(avaliacoes, "Claude")
    assert claude["busca_top3"] == (0, 1)
    assert claude["nao_encontrei_ok"] == (0, 0)
