"""Testes da conferência por fora, usando a API com serviços de mentira."""

from conferir_api import conferir
from test_api import CHAVES, Mentira


def com_respostas_certas():
    mentira = Mentira()
    original = mentira.chamar_modelo
    mentira.chamar_modelo = lambda p, e=None, nome="gemini": (
        "São 53 tickets." if nome == "v5-perguntar" and not e else original(p, e, nome))
    return mentira


def test_tudo_certo():
    itens = conferir(com_respostas_certas().cliente(), CHAVES["atendimento"], CHAVES["gestao"])
    assert len(itens) == 7 and all(certo for _, certo, _ in itens)


def test_percebe_resposta_errada():
    itens = conferir(Mentira().cliente(), CHAVES["atendimento"], CHAVES["gestao"])  # a de mentira diz 200, não 53
    assert [nome for nome, certo, _ in itens if not certo] == ["/perguntar responde 53"]
