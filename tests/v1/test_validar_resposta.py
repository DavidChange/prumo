"""Testes da função validar_resposta (src/v1/classificar.py).

Não chamam o Gemini nem usam internet: só passam textos prontos para a função.
Uso (na raiz do projeto, com o .venv ativo):
    pytest
"""

import pytest

from classificar import RespostaInvalida, validar_resposta


# 0. Caminho feliz: uma resposta correta precisa passar.
#    Sem este teste, uma função que recusasse tudo passaria em todos os outros.
def test_resposta_correta_passa():
    resposta = '{"tema": "pix", "urgencia": "alta", "sentimento": "negativo"}'
    assert validar_resposta(resposta) == {
        "tema": "pix",
        "urgencia": "alta",
        "sentimento": "negativo",
    }


# 1. Resposta que não é JSON válido: texto livre, JSON quebrado ou resposta vazia.
@pytest.mark.parametrize("resposta", [
    "O tema é pix e a urgência é alta.",          # texto livre
    '{"tema": "pix", "urgencia": "alta"',          # JSON quebrado (falta fechar)
    "",                                            # resposta vazia
    None,                                          # o modelo não devolveu nada
])
def test_resposta_que_nao_e_json_e_recusada(resposta):
    with pytest.raises(RespostaInvalida, match="não é um JSON válido"):
        validar_resposta(resposta)


# 1b. JSON válido, mas não é um objeto com chaves (ex.: uma lista).
def test_json_que_nao_e_objeto_e_recusado():
    with pytest.raises(RespostaInvalida, match="não é um objeto"):
        validar_resposta('["pix", "alta", "negativo"]')


# 2. Campo obrigatório faltando.
def test_campo_faltando_e_recusado():
    resposta = '{"tema": "pix", "sentimento": "negativo"}'   # sem "urgencia"
    with pytest.raises(RespostaInvalida, match="campo ausente: urgencia"):
        validar_resposta(resposta)


# 3. Valor fora da lista permitida (rótulo inventado pelo modelo).
@pytest.mark.parametrize("resposta, campo", [
    ('{"tema": "pix", "urgencia": "critica", "sentimento": "negativo"}', "urgencia"),
    ('{"tema": "emprestimo", "urgencia": "alta", "sentimento": "negativo"}', "tema"),
])
def test_valor_fora_da_lista_e_recusado(resposta, campo):
    with pytest.raises(RespostaInvalida, match=f"valor não permitido em {campo}"):
        validar_resposta(resposta)
# 4. Campo extra não permitido (além dos três esperados).
def test_campo_extra_e_recusado():
    resposta = '{"tema": "pix", "urgencia": "alta", "sentimento": "negativo", "explicacao": "teste"}'
    with pytest.raises(RespostaInvalida, match="campos extras não permitidos"):
        validar_resposta(resposta)
