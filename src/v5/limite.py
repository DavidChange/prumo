"""Limite de uso da API, contado em chamadas ao modelo e guardado no Postgres (Decisão 4).

Conta chamadas, e não pedidos, porque uma pergunta à v2 pode gastar mais de uma. Fica no banco
porque a memória da API zera quando o Render dorme. Sem o banco, não há chamada ao modelo.
"""

from typing import Callable

import psycopg

from banco import conectar

LIMITES = {
    "atendimento": {"minuto": 6, "dia": 120},
    "gestao": {"minuto": 6, "dia": 80},
}

# O dia vira à meia-noite do Pacífico, junto com a cota gratuita do Gemini.
SQL_CONTAR = """
SELECT COUNT(*) FILTER (WHERE momento > now() - interval '1 minute'),
       COUNT(*) FILTER (WHERE momento >= date_trunc('day', now(), 'America/Los_Angeles'))
FROM uso WHERE perfil = %s
"""


class LimiteAtingido(Exception):
    def __init__(self, periodo: str):
        self.periodo = periodo
        super().__init__("Limite de uso por minuto atingido. Espere um minuto e tente de novo."
                         if periodo == "minuto" else "Limite de uso do dia atingido. Tente de novo amanhã.")


def reservar_chamada(perfil: str, abrir: Callable[[], psycopg.Connection] = conectar) -> None:
    """Registra uma chamada antes de ela acontecer, ou levanta LimiteAtingido."""
    limite = LIMITES[perfil]
    with abrir() as conexao:
        # Trava por perfil: dois pedidos ao mesmo tempo não passam juntos pela última vaga.
        conexao.execute("SELECT pg_advisory_xact_lock(hashtext(%s))", (f"prumo-uso-{perfil}",))
        no_minuto, no_dia = conexao.execute(SQL_CONTAR, (perfil,)).fetchone()
        if no_dia >= limite["dia"]:
            raise LimiteAtingido("dia")
        if no_minuto >= limite["minuto"]:
            raise LimiteAtingido("minuto")
        conexao.execute("INSERT INTO uso (perfil) VALUES (%s)", (perfil,))
        conexao.execute("DELETE FROM uso WHERE momento < now() - interval '7 days'")
