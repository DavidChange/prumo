"""Confere o servidor MCP de ponta a ponta: um cliente MCP usa as três ferramentas contra a API.

O cliente abre o servidor_mcp.py como um assistente abriria (por stdio), lista as ferramentas e
chama cada uma. Gasta 4 chamadas ao modelo. Grava resultados/v5/conferencia_mcp.md, com as respostas.
As chaves vêm do .env, lidas pelo próprio servidor, e não são mostradas.

Uso (na raiz do projeto):
    python src/v5/conferir_mcp.py --url https://...
"""

import argparse
import asyncio
import json
import sys
import time
from pathlib import Path

import httpx
from mcp import Client, StdioServerParameters

RAIZ_PROJETO = Path(__file__).resolve().parent.parent.parent
CAMINHO_RELATORIO = RAIZ_PROJETO / "resultados" / "v5" / "conferencia_mcp.md"

# ferramenta, argumentos, o que se espera e como conferir
CHAMADAS = [
    ("sugerir_resposta", {"mensagem": "meu cpf é 123.456.789-00, perdi meu cartão, quanto custa outro?"},
     "cita a TAR-06 e mascara o CPF",
     lambda r: r.get("dado_pessoal_mascarado") is True and "TAR-06" in [f["id"] for f in r.get("fontes", [])]),
    ("classificar_chamado", {"mensagem": "perdi meu cartão e preciso de outro hoje"},
     "tema cartao", lambda r: r.get("tema") == "cartao"),
    ("perguntar_gestao", {"pergunta": "Quantos tickets de cartão existem?"},
     "responde 53", lambda r: "53" in (r.get("resposta") or "")),
]


async def conferir(servidor) -> tuple[list[str], list[dict]]:
    """Devolve as ferramentas listadas e, por chamada, o que voltou e se está certo."""
    itens = []
    async with Client(servidor) as cliente:
        ferramentas = [f.name for f in (await cliente.list_tools()).tools]
        for nome, argumentos, esperado, certo in CHAMADAS:
            inicio = time.monotonic()
            resultado = await cliente.call_tool(nome, argumentos)
            resposta = {} if resultado.is_error else json.loads(resultado.content[0].text)
            itens.append({"ferramenta": nome, "pedido": argumentos, "esperado": esperado, "resposta": resposta,
                          "certo": bool(certo(resposta)), "segundos": time.monotonic() - inicio})
    return ferramentas, itens


def montar_relatorio(ferramentas: list[str], itens: list[dict], url: str) -> str:
    linhas = ["# v5 — Conferência do servidor MCP", "",
              f"Gerado por `src/v5/conferir_mcp.py`: um cliente MCP, por stdio, com a API em {url}.", "",
              f"Ferramentas listadas: {', '.join(f'`{f}`' for f in ferramentas)}", "",
              "| Ferramenta | Esperado | Resultado | Tempo |", "|---|---|---|---|"]
    linhas += [f"| `{i['ferramenta']}` | {i['esperado']} | {'certo' if i['certo'] else '**ERRADO**'} "
               f"| {i['segundos']:.1f} s |" for i in itens]
    for i in itens:
        linhas += ["", f"## `{i['ferramenta']}`", "", "```json", json.dumps(i["pedido"], ensure_ascii=False),
                   json.dumps(i["resposta"], ensure_ascii=False, indent=2), "```"]
    return "\n".join(linhas) + "\n"


def main(argumentos=None) -> int:
    parser = argparse.ArgumentParser(description="Confere o servidor MCP com um cliente de verdade.")
    parser.add_argument("--url", required=True)
    url = parser.parse_args(argumentos).url.rstrip("/")
    httpx.get(f"{url}/saude", timeout=120).raise_for_status()  # acorda o serviço, se estiver dormindo
    servidor = StdioServerParameters(command=sys.executable, args=[str(Path(__file__).parent / "servidor_mcp.py")],
                                     env={"PRUMO_URL": url})
    ferramentas, itens = asyncio.run(conferir(servidor))
    relatorio = montar_relatorio(ferramentas, itens, url)
    CAMINHO_RELATORIO.write_text(relatorio, encoding="utf-8")
    print(relatorio)
    return 0 if all(i["certo"] for i in itens) else 1


if __name__ == "__main__":
    sys.exit(main())
