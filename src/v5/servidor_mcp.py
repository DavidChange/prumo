"""Servidor MCP do Prumo: deixa um assistente (como o Claude Desktop) usar a API como ferramentas.

Roda no computador do usuário e só repassa os pedidos para a API: chave, limite, máscara, banco e
modelo ficam lá. Nenhuma ferramenta envia mensagem, altera chamado ou recebe SQL.

A ferramenta só aparece se a chave dela estiver configurada (.env na raiz do projeto, ou ambiente):
    PRUMO_URL            endereço da API (padrão: http://127.0.0.1:8000)
    CHAVE_ATENDIMENTO    mostra sugerir_resposta e classificar_chamado
    CHAVE_GESTAO         mostra perguntar_gestao

Atenção: o texto passa pelo assistente antes de chegar à máscara da API. Não use dados reais.
"""

import os
from pathlib import Path
from urllib.parse import urlparse

import httpx
from dotenv import load_dotenv
from mcp.server.mcpserver import MCPServer
from mcp.types import ToolAnnotations

ENDERECO_LOCAL = "http://127.0.0.1:8000"
SEGUNDOS_DE_ESPERA = 45  # acima disso, o assistente poderia desistir antes do aviso
ACORDANDO = ("O Prumo está acordando: no plano gratuito, o serviço dorme quando fica parado. "
             "Tente de novo em cerca de um minuto.")

# É um aviso para o assistente, não uma trava: quem garante a leitura é a API e o banco.
SO_LEITURA = ToolAnnotations(read_only_hint=True, destructive_hint=False, idempotent_hint=True, open_world_hint=False)


def chamar_api(cliente: httpx.Client, rota: str, chave: str, corpo: dict) -> dict:
    """Devolve a resposta da API ou {"erro": aviso}. Nunca inclui a chave no que volta."""
    try:
        resposta = cliente.post(rota, json=corpo, headers={"X-API-Key": chave})
    except httpx.TransportError:
        return {"erro": ACORDANDO}
    if resposta.status_code == 200:
        return resposta.json()
    if resposta.status_code == 422:
        return {"erro": "O texto precisa ter de 1 a 1.000 caracteres."}
    try:
        return {"erro": resposta.json()["detail"]}
    except (ValueError, KeyError, TypeError):
        return {"erro": ACORDANDO}  # enquanto acorda, o Render pode responder com uma página dele


def conferir_endereco(url: str) -> str:
    """A chave só viaja por HTTPS, a não ser para o próprio computador."""
    partes = urlparse(url)
    if partes.scheme == "https" or (partes.scheme == "http" and partes.hostname in ("127.0.0.1", "localhost")):
        return url.rstrip("/")
    raise RuntimeError("PRUMO_URL precisa começar com https:// (ou ser o endereço local).")


def criar_servidor(url: str, chave_atendimento: str = "", chave_gestao: str = "", transporte=None) -> MCPServer:
    cliente = httpx.Client(base_url=conferir_endereco(url), timeout=SEGUNDOS_DE_ESPERA, transport=transporte)
    servidor = MCPServer(
        name="prumo", version="5.0",
        instructions="Ferramentas do Prumo, copiloto de atendimento da Vereda, uma fintech fictícia. "
                     "As respostas são sugestões: uma pessoa confere antes de enviar ao cliente.")

    if chave_atendimento:
        @servidor.tool(annotations=SO_LEITURA)
        def sugerir_resposta(mensagem: str) -> dict:
            """Sugere uma resposta à mensagem de um cliente, citando a política da Vereda que a sustenta.

            Se a situação for "nao_usar" ou "nao_encontrei", não escreva uma resposta por conta própria:
            mostre o aviso à pessoa.
            """
            return chamar_api(cliente, "/sugerir", chave_atendimento, {"mensagem": mensagem})

        @servidor.tool(annotations=SO_LEITURA)
        def classificar_chamado(mensagem: str) -> dict:
            """Classifica a mensagem de um cliente por tema, urgência e sentimento."""
            return chamar_api(cliente, "/classificar", chave_atendimento, {"mensagem": mensagem})

    if chave_gestao:
        @servidor.tool(annotations=SO_LEITURA)
        def perguntar_gestao(pergunta: str, conversa: str | None = None) -> dict:
            """Responde a uma pergunta da gestão sobre os chamados (volumes, prazos, reincidência).

            Para continuar o assunto, envie em "conversa" o número devolvido na resposta anterior.
            """
            corpo = {"pergunta": pergunta, **({"conversa": conversa} if conversa else {})}
            return chamar_api(cliente, "/perguntar", chave_gestao, corpo)

    return servidor


if __name__ == "__main__":
    load_dotenv(Path(__file__).resolve().parent.parent.parent / ".env")
    criar_servidor(
        os.environ.get("PRUMO_URL") or ENDERECO_LOCAL,
        os.environ.get("CHAVE_ATENDIMENTO", ""),
        os.environ.get("CHAVE_GESTAO", ""),
    ).run()
