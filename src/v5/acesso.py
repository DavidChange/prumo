"""Chaves de acesso da API: uma por perfil, e cada uma abre só as rotas do seu perfil.

As chaves vêm do ambiente (.env ou variáveis do Render). Para criar uma:
    python -c "import secrets; print(secrets.token_urlsafe(32))"
"""

import os
import secrets

from fastapi import Depends, HTTPException
from fastapi.security import APIKeyHeader

VARIAVEIS = {"atendimento": "CHAVE_ATENDIMENTO", "gestao": "CHAVE_GESTAO"}
TAMANHO_MINIMO = 24

cabecalho = APIKeyHeader(name="X-API-Key", auto_error=False, description="Chave de atendimento ou de gestão")


def ler_chaves() -> dict[str, str]:
    """Para a API na hora de ligar, e não no primeiro pedido, se uma chave faltar ou for fraca."""
    chaves = {perfil: os.environ.get(nome, "") for perfil, nome in VARIAVEIS.items()}
    fracas = [VARIAVEIS[perfil] for perfil, chave in chaves.items() if len(chave) < TAMANHO_MINIMO]
    if fracas:
        raise RuntimeError(f"Chave ausente ou com menos de {TAMANHO_MINIMO} caracteres: {', '.join(fracas)}")
    if len(set(chaves.values())) != len(chaves):
        raise RuntimeError("As chaves de atendimento e de gestão não podem ser iguais.")
    return chaves


def perfil_da_chave(recebida: str | None, chaves: dict[str, str]) -> str | None:
    """Compara com todas, em tempo constante: o tempo de resposta não dá pista da chave certa."""
    encontrado = None
    for perfil, chave in chaves.items():
        if secrets.compare_digest((recebida or "").encode(), chave.encode()):
            encontrado = perfil
    return encontrado


def exigir(perfil: str, chaves: dict[str, str]):
    """A dependência que roda antes da rota: 401 sem chave válida, 403 com a chave de outro perfil."""
    def conferir(recebida: str | None = Depends(cabecalho)) -> str:
        dono = perfil_da_chave(recebida, chaves)
        if dono is None:
            raise HTTPException(401, "Chave de acesso ausente ou inválida. Envie no cabeçalho X-API-Key.")
        if dono != perfil:
            raise HTTPException(403, f"Esta chave não abre esta rota. Use a chave de {perfil}.")
        return dono
    return conferir
