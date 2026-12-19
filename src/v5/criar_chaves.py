"""Cria as chaves de acesso da API no .env, se ainda não existirem. Não mostra o valor delas.

Só acrescenta linhas no final: nada do que já está no .env é alterado nem mostrado.

Uso (na raiz do projeto):
    python src/v5/criar_chaves.py
"""

import secrets
from pathlib import Path

from acesso import VARIAVEIS

CAMINHO_ENV = Path(__file__).resolve().parent.parent.parent / ".env"


def criar_chaves(caminho: Path = CAMINHO_ENV) -> list[str]:
    """Devolve os nomes das chaves criadas."""
    atual = caminho.read_text(encoding="utf-8") if caminho.exists() else ""
    existentes = {linha.split("=", 1)[0].strip() for linha in atual.splitlines() if "=" in linha}
    novas = [nome for nome in VARIAVEIS.values() if nome not in existentes]
    if novas:
        separador = "\n" if atual and not atual.endswith("\n") else ""
        with caminho.open("a", encoding="utf-8") as arquivo:
            arquivo.write(separador + "".join(f"{nome}={secrets.token_urlsafe(32)}\n" for nome in novas))
    return novas


if __name__ == "__main__":
    print(f"Chaves criadas: {', '.join(criar_chaves()) or 'nenhuma, já existiam'}")
