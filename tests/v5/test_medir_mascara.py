"""Testes da medição da máscara nas 10 mensagens novas (sem API)."""

import json

from medir_mascara import CAMINHO_MENSAGENS, medir, montar_relatorio


def test_as_dez_mensagens_passam():
    resultados = medir(json.loads(CAMINHO_MENSAGENS.read_text(encoding="utf-8")))
    assert [r["com_dado"] for r in resultados] == [True] * 6 + [False] * 4
    assert [r["id"] for r in resultados if not r["certo"]] == []


def test_mascarar_de_menos_e_de_mais_contam_como_erro():
    cpf = "cpf 349.812.507-26"
    resultados = medir([
        {"id": "deixou passar", "mensagem": "cpf por extenso: tres quatro nove", "esperado": "cpf por extenso: [CPF]"},
        {"id": "mascarou a mais", "mensagem": cpf, "esperado": None},
    ])
    assert [r["certo"] for r in resultados] == [False, False]
    relatorio = montar_relatorio(resultados, "abc")
    assert "**0 de 1**" in relatorio and relatorio.count("**ERRADO**") == 2
