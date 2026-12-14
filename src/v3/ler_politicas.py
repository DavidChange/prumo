"""Lê as políticas da Vereda e corta cada arquivo em trechos.

Regra da v3: um item numerado da política (título "## XXX-00 — Título") = um trecho.
Nenhuma chamada de API: é só leitura de texto.

Uso (na raiz do projeto, com o .venv ativo):
    python src/v3/ler_politicas.py
"""

import re
from pathlib import Path

# ==============================================================================
# PASSO 1: Onde estão as políticas e qual prefixo cada arquivo pode ter
# ==============================================================================
RAIZ_PROJETO = Path(__file__).resolve().parent.parent.parent
PASTA_POLITICAS = RAIZ_PROJETO / "data" / "v3" / "politicas"

PREFIXO_POR_ARQUIVO = {
    "cartao.md": "CAR",
    "contestacao.md": "CON",
    "prazos.md": "PRZ",
    "tarifas.md": "TAR",
}

# Um título de item válido: "## CON-02 — Prazo para contestar ..."
TITULO_DO_ITEM = re.compile(r"^## ([A-Z]{3}-\d{2}) — (.+)$")


# ==============================================================================
# PASSO 2: Ler os 4 arquivos e montar a lista de trechos
# ==============================================================================
def ler_politicas(pasta: Path = PASTA_POLITICAS) -> list[dict]:
    """Devolve uma lista de trechos: {"id", "titulo", "texto", "documento"}.

    Para em vez de adivinhar: um título "## " fora do padrão gera erro, porque
    engolir esse título dentro do trecho anterior misturaria duas regras.
    """
    trechos = []
    for nome_arquivo in sorted(PREFIXO_POR_ARQUIVO):
        atual = None
        for linha in (pasta / nome_arquivo).read_text(encoding="utf-8").splitlines():
            achou = TITULO_DO_ITEM.match(linha)
            if achou:
                atual = {
                    "id": achou.group(1),
                    "titulo": achou.group(2),
                    "texto": "",
                    "documento": nome_arquivo,
                }
                trechos.append(atual)
            elif linha.startswith("## "):
                raise ValueError(f"Título fora do padrão em {nome_arquivo}: {linha!r}")
            elif atual is not None and linha.strip():
                # linhas antes do primeiro item (título do documento, aviso) ficam de fora
                atual["texto"] = (atual["texto"] + " " + linha.strip()).strip()
    return trechos


if __name__ == "__main__":
    for trecho in ler_politicas():
        print(f"{trecho['id']}  {trecho['titulo']}")
