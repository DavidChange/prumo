"""Leva o Prumo para o endereço público: dados para o Neon e variáveis para o Render.

Precisa de NEON_DATABASE_URL no .env. Nenhum comando mostra senha, chave ou endereço.

Uso (na raiz do projeto, no Mac):
    python src/v5/preparar_deploy.py --migrar    # cria o leitor, copia os dados e prova que nada mudou
    python src/v5/preparar_deploy.py --copiar    # põe as variáveis do Render na área de transferência
"""

import argparse
import os
import secrets
import subprocess
import sys
from pathlib import Path
from urllib.parse import quote, urlsplit, urlunsplit

from dotenv import dotenv_values

import migrar_banco
import provar_migracao
from banco import RAIZ_PROJETO, USUARIO_LEITOR

CAMINHO_ENV = RAIZ_PROJETO / ".env"
DONO, LEITOR = "NEON_DATABASE_URL", "NEON_DATABASE_URL_LEITOR"

# nome no Render -> nome no .env. A chave da Anthropic fica de fora: só o juiz da v4 a usa.
VARIAVEIS_DO_RENDER = {
    "DATABASE_URL": DONO,
    "DATABASE_URL_LEITOR": LEITOR,
    "GEMINI_API_KEY": "GEMINI_API_KEY",
    "CHAVE_ATENDIMENTO": "CHAVE_ATENDIMENTO",
    "CHAVE_GESTAO": "CHAVE_GESTAO",
    "LANGFUSE_PUBLIC_KEY": "LANGFUSE_PUBLIC_KEY",
    "LANGFUSE_SECRET_KEY": "LANGFUSE_SECRET_KEY",
    "LANGFUSE_BASE_URL": "LANGFUSE_BASE_URL",
}


def endereco_do_leitor_no_neon(endereco_do_dono: str, senha: str) -> str:
    """O mesmo servidor e o mesmo banco, com o usuário que só lê."""
    partes = urlsplit(endereco_do_dono)
    servidor = partes.netloc.rsplit("@", 1)[1]
    return urlunsplit(partes._replace(netloc=f"{USUARIO_LEITOR}:{quote(senha, safe='')}@{servidor}"))


def garantir_leitor(caminho: Path = CAMINHO_ENV) -> dict[str, str]:
    """Cria a senha do leitor uma vez só e acrescenta o endereço dele no .env."""
    valores = dotenv_values(caminho)
    if not valores.get(DONO):
        raise SystemExit(f"Falta {DONO} no .env.")
    if not valores.get(LEITOR):
        texto = caminho.read_text(encoding="utf-8")
        with caminho.open("a", encoding="utf-8") as arquivo:
            novo = endereco_do_leitor_no_neon(valores[DONO], secrets.token_urlsafe(32))
            arquivo.write(("" if texto.endswith("\n") else "\n") + f"{LEITOR}={novo}\n")
    return dotenv_values(caminho)


def variaveis_do_render(valores: dict[str, str]) -> str:
    faltando = [no_env for no_env in VARIAVEIS_DO_RENDER.values() if not valores.get(no_env)]
    if faltando:
        raise SystemExit(f"Faltam no .env: {', '.join(faltando)}")
    return "".join(f"{nome}={valores[no_env]}\n" for nome, no_env in VARIAVEIS_DO_RENDER.items())


def migrar(valores: dict[str, str]) -> int:
    os.environ["DATABASE_URL"], os.environ["DATABASE_URL_LEITOR"] = valores[DONO], valores[LEITOR]
    migrar_banco.main()
    provar_migracao.CAMINHO_RELATORIO = RAIZ_PROJETO / "resultados" / "v5" / "migracao_neon.md"
    return provar_migracao.main([])


def main(argumentos=None) -> int:
    parser = argparse.ArgumentParser(description="Prepara o endereço público do Prumo.")
    parser.add_argument("--migrar", action="store_true", help="copia os dados para o Neon e prova")
    parser.add_argument("--copiar", action="store_true", help="variáveis do Render na área de transferência")
    args = parser.parse_args(argumentos)
    if not (args.migrar or args.copiar):
        parser.error("escolha --migrar ou --copiar")
    valores = garantir_leitor()
    resultado = migrar(valores) if args.migrar else 0
    if args.copiar:
        subprocess.run(["pbcopy"], input=variaveis_do_render(valores).encode(), check=True)
        print(f"Copiadas, sem mostrar: {', '.join(VARIAVEIS_DO_RENDER)}")
    return resultado


if __name__ == "__main__":
    sys.exit(main())
