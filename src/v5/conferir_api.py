"""Confere uma API do Prumo no ar, por fora: acesso, as três rotas e o tempo de resposta.

Serve para o Docker local e para o endereço público. Lê as chaves do .env e não as mostra.
Gasta 4 chamadas ao modelo. Grava o resultado em resultados/v5/conferencia_<nome>.md.

Uso (na raiz do projeto):
    python src/v5/conferir_api.py --nome docker
    python src/v5/conferir_api.py --nome publico --url https://...
"""

import argparse
import os
import sys
import time

import httpx
from dotenv import load_dotenv

from banco import RAIZ_PROJETO
from servidor_mcp import ENDERECO_LOCAL, conferir_endereco

SUGERIR = {"mensagem": "meu cpf é 123.456.789-00, perdi meu cartão, quanto custa outro?"}
CLASSIFICAR = {"mensagem": "perdi meu cartão e preciso de outro hoje"}
PERGUNTAR = {"pergunta": "Quantos tickets de cartão existem?"}


def conferir(cliente: httpx.Client, atendimento: str, gestao: str) -> list[tuple[str, bool, str]]:
    """Devolve (o que foi conferido, deu certo?, detalhe)."""
    itens = []

    def pedir(rota, corpo, chave=None):
        inicio = time.monotonic()
        resposta = cliente.post(rota, json=corpo, headers={"X-API-Key": chave} if chave else {})
        return resposta, f"{time.monotonic() - inicio:.1f} s"

    inicio = time.monotonic()
    saude = cliente.get("/saude")
    itens.append(("No ar, sem chave", saude.status_code == 200, f"{time.monotonic() - inicio:.1f} s"))

    rotas = [("/sugerir", SUGERIR, gestao), ("/classificar", CLASSIFICAR, gestao), ("/perguntar", PERGUNTAR, atendimento)]
    for rota, corpo, outra in rotas:
        codigos = [pedir(rota, corpo, chave)[0].status_code for chave in (None, "chave-errada", outra)]
        itens.append((f"{rota} recusa sem chave, com chave errada e com a do outro perfil",
                      codigos == [401, 401, 403], str(codigos)))

    resposta, tempo = pedir("/sugerir", SUGERIR, atendimento)
    corpo = resposta.json()
    itens.append(("/sugerir cita a TAR-06 e mascara o CPF",
                  resposta.status_code == 200 and corpo["dado_pessoal_mascarado"]
                  and "TAR-06" in [f["id"] for f in corpo["fontes"]], tempo))
    resposta, tempo = pedir("/classificar", CLASSIFICAR, atendimento)
    itens.append(("/classificar responde tema cartao",
                  resposta.status_code == 200 and resposta.json()["tema"] == "cartao", tempo))
    resposta, tempo = pedir("/perguntar", PERGUNTAR, gestao)
    itens.append(("/perguntar responde 53", resposta.status_code == 200 and "53" in resposta.json()["resposta"], tempo))
    return itens


def main(argumentos=None) -> int:
    parser = argparse.ArgumentParser(description="Confere uma API do Prumo no ar.")
    parser.add_argument("--url", default=ENDERECO_LOCAL)
    parser.add_argument("--nome", required=True, help="nome do relatório (ex.: docker, publico)")
    args = parser.parse_args(argumentos)
    load_dotenv(RAIZ_PROJETO / ".env")
    # 120 s: o primeiro acesso ao Render pode levar cerca de um minuto
    with httpx.Client(base_url=conferir_endereco(args.url), timeout=120) as cliente:
        itens = conferir(cliente, os.environ["CHAVE_ATENDIMENTO"], os.environ["CHAVE_GESTAO"])
    linhas = [f"# v5 — Conferência da API no ar: {args.nome}", "", "Gerado por `src/v5/conferir_api.py`.", "",
              "| Conferência | Resultado | Detalhe |", "|---|---|---|"]
    linhas += [f"| {nome} | {'certo' if certo else '**ERRADO**'} | {detalhe} |" for nome, certo, detalhe in itens]
    relatorio = "\n".join(linhas) + "\n"
    (RAIZ_PROJETO / "resultados" / "v5" / f"conferencia_{args.nome}.md").write_text(relatorio, encoding="utf-8")
    print(relatorio)
    return 0 if all(certo for _, certo, _ in itens) else 1


if __name__ == "__main__":
    sys.exit(main())
