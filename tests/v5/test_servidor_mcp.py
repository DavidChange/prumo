"""Testes do servidor MCP com uma API de mentira: um cliente MCP de verdade chama as ferramentas."""

import asyncio
import json

import httpx
import pytest
from mcp import Client

from servidor_mcp import ACORDANDO, criar_servidor

ATENDIMENTO, GESTAO = "a" * 32, "g" * 32


def api(codigo=200, corpo=None, erro=None, pedidos=None):
    def responder(pedido):
        if pedidos is not None:
            pedidos.append(pedido)
        if erro:
            raise erro
        return httpx.Response(codigo, **({"text": corpo} if isinstance(corpo, str) else {"json": corpo or {}}))
    return httpx.MockTransport(responder)


def usar(servidor, acao):
    async def rodar():
        async with Client(servidor) as cliente:
            return await acao(cliente)
    return asyncio.run(rodar())


def chamar(servidor, ferramenta, **argumentos):
    resultado = usar(servidor, lambda c: c.call_tool(ferramenta, argumentos))
    assert not resultado.is_error
    return json.loads(resultado.content[0].text)


@pytest.mark.parametrize("atendimento, gestao, esperadas", [
    (ATENDIMENTO, GESTAO, {"sugerir_resposta", "classificar_chamado", "perguntar_gestao"}),
    (ATENDIMENTO, "", {"sugerir_resposta", "classificar_chamado"}),
    ("", GESTAO, {"perguntar_gestao"}),
    ("", "", set()),
])
def test_sem_a_chave_a_ferramenta_nao_aparece(atendimento, gestao, esperadas):
    ferramentas = usar(criar_servidor("https://x", atendimento, gestao), lambda c: c.list_tools()).tools
    assert {f.name for f in ferramentas} == esperadas
    assert all(f.annotations.read_only_hint for f in ferramentas)


def test_cada_ferramenta_usa_a_sua_rota_e_a_sua_chave():
    pedidos = []
    servidor = criar_servidor("https://x", ATENDIMENTO, GESTAO, api(corpo={"ok": 1}, pedidos=pedidos))
    assert chamar(servidor, "sugerir_resposta", mensagem="oi") == {"ok": 1}
    chamar(servidor, "classificar_chamado", mensagem="oi")
    chamar(servidor, "perguntar_gestao", pergunta="quantos?")
    chamar(servidor, "perguntar_gestao", pergunta="e pix?", conversa="c1")
    assert [(p.url.path, p.headers["X-API-Key"]) for p in pedidos] == [
        ("/sugerir", ATENDIMENTO), ("/classificar", ATENDIMENTO), ("/perguntar", GESTAO), ("/perguntar", GESTAO)]
    assert json.loads(pedidos[2].content) == {"pergunta": "quantos?"}
    assert json.loads(pedidos[3].content) == {"pergunta": "e pix?", "conversa": "c1"}


def test_resposta_reprovada_chega_sem_o_texto():
    corpo = {"situacao": "nao_usar", "resposta": None, "aviso": "Não usar: valor sem fonte."}
    assert chamar(criar_servidor("https://x", ATENDIMENTO, "", api(corpo=corpo)),
                  "sugerir_resposta", mensagem="oi") == corpo


@pytest.mark.parametrize("transporte", [
    api(erro=httpx.ReadTimeout("demorou")), api(erro=httpx.ConnectError("caiu")), api(502, "<html>Render</html>")])
def test_servico_dormindo_vira_aviso(transporte):
    assert chamar(criar_servidor("https://x", ATENDIMENTO, "", transporte),
                  "sugerir_resposta", mensagem="oi") == {"erro": ACORDANDO}


@pytest.mark.parametrize("codigo", [401, 429, 503])
def test_erro_da_api_vira_aviso_sem_a_chave(codigo):
    saida = chamar(criar_servidor("https://x", ATENDIMENTO, "", api(codigo, {"detail": "aviso da API"})),
                   "sugerir_resposta", mensagem="oi")
    assert saida == {"erro": "aviso da API"}


def test_chave_nao_viaja_sem_criptografia():
    criar_servidor("http://127.0.0.1:8000")
    with pytest.raises(RuntimeError, match="https"):
        criar_servidor("http://prumo.exemplo.com")
