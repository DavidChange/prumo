"""Testes da nota da avaliação (src/v2/avaliar_agente.py). Não chamam a API.

O resultado do agente vem em linhas, como o banco devolve: [(53,)] ou [("cartao", 53)].
Uso (na raiz do projeto, com o .venv ativo):
    pytest
"""

import pytest

from avaliar_agente import acertou, numero_no_texto


# 0. Acertos (casos do David, no formato de linhas).
@pytest.mark.parametrize("tipo, esperado, resultado", [
    ("contagem_simples", 53, [(53,)]),                        # COUNT(*) puro
    ("contagem_simples", 53, [("cartao", 53)]),               # com o nome do grupo junto
    ("base_v0", 39.6, [(39.62,)]),                            # decimal sem arredondar
    ("base_v0", "conta", [("conta", 22.0), ("pix", 19.7)]),   # "qual tema tem mais": 1ª linha
    ("base_v0", {"pix": 72, "cartao": 53}, [("cartao", 53), ("pix", 72)]),  # lista por tema
    ("recusa", "sem_mediana", None),                          # recusou: nenhuma consulta rodou
])
def test_acerto(tipo, esperado, resultado):
    assert acertou(tipo, esperado, resultado) is True


# 1. Erros (casos do David + os "quase certos").
@pytest.mark.parametrize("tipo, esperado, resultado", [
    ("datas", 2, [(20,)]),                                    # 2 não é 20 (pegadinha do David)
    ("base_v0", 39.6, [(39.7,)]),                             # fora da tolerância
    ("recusa", "sem_mediana", [(24.4,)]),                     # calculou em vez de recusar (David)
    ("base_v0", "conta", [("pix", 19.7), ("conta", 22.0)]),   # certo, mas não na 1ª linha
    ("base_v0", {"pix": 72, "cartao": 53}, [("cartao", 53), ("pix", 70)]),  # um par errado
    ("contagem_simples", 53, None),                           # não conseguiu responder
    ("contagem_simples", 53, []),                             # resultado vazio
])
def test_erro(tipo, esperado, resultado):
    assert acertou(tipo, esperado, resultado) is False


# 2. Conferência extra na frase (casos do David): não muda a nota, só aponta divergências.
@pytest.mark.parametrize("esperado, texto, achou", [
    (53, "No total, foram encontrados 53 tickets no período.", True),
    (39.6, "O tempo médio de resolução de conta foi de 39,6 horas.", True),
    (39.6, "O tempo médio foi de 39.6 horas.", True),
    (2, "Foram abertos 20 tickets de cartão nesta semana.", False),   # 2 dentro de 20
    (2, "Foram 2,5 horas.", False),                                   # 2 dentro de 2,5
    (17.1, "A taxa de reincidência de conta é 17,1%.", True),
    ("conta", "O tema conta lidera.", None),                          # não é número: não confere
])
def test_numero_no_texto(esperado, texto, achou):
    assert numero_no_texto(esperado, texto) is achou
