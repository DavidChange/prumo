"""Testes da conferência do servidor MCP, com a API de mentira (sem rede)."""

import asyncio

import httpx

from conferir_mcp import conferir, montar_relatorio
from servidor_mcp import criar_servidor

CERTAS = {
    "/sugerir": {"dado_pessoal_mascarado": True, "fontes": [{"id": "TAR-06"}]},
    "/classificar": {"tema": "cartao"},
    "/perguntar": {"resposta": "Existem 53 tickets."},
}


def rodar(respostas: dict, codigo: int = 200):
    transporte = httpx.MockTransport(lambda pedido: httpx.Response(codigo, json=respostas[pedido.url.path]))
    return asyncio.run(conferir(criar_servidor("https://prumo.teste", "chave-a", "chave-g", transporte)))


def test_tres_ferramentas_certas():
    ferramentas, itens = rodar(CERTAS)
    assert ferramentas == ["sugerir_resposta", "classificar_chamado", "perguntar_gestao"]
    assert [i["certo"] for i in itens] == [True, True, True]
    assert "chave-a" not in montar_relatorio(ferramentas, itens, "https://prumo.teste")


def test_resposta_errada_ou_aviso_de_erro_nao_passa():
    erradas = {"/sugerir": {"dado_pessoal_mascarado": False, "fontes": [{"id": "TAR-06"}]},
               "/classificar": {"tema": "pix"}, "/perguntar": {"resposta": "Existem 35 tickets."}}
    assert [i["certo"] for i in rodar(erradas)[1]] == [False, False, False]
    recusa = {rota: {"detail": "Chave inválida."} for rota in CERTAS}
    assert [i["certo"] for i in rodar(recusa, 401)[1]] == [False, False, False]
