"""Testes do limite de uso (precisam do Postgres local)."""

from concurrent.futures import ThreadPoolExecutor

import pytest

from banco import SQL_CRIAR_USO
from limite import LIMITES, LimiteAtingido, reservar_chamada


@pytest.fixture
def banco(abrir_banco):
    with abrir_banco() as conexao:
        conexao.execute(SQL_CRIAR_USO)
    return abrir_banco


def registrar(banco, perfil, quantidade, ha):
    with banco() as conexao:
        conexao.execute("INSERT INTO uso (perfil, momento) SELECT %s, now() - %s::interval "
                        "FROM generate_series(1, %s)", (perfil, ha, quantidade))


def test_seis_por_minuto_e_a_setima_e_recusada(banco):
    for _ in range(6):
        reservar_chamada("atendimento", banco)
    with pytest.raises(LimiteAtingido) as erro:
        reservar_chamada("atendimento", banco)
    assert erro.value.periodo == "minuto"


def test_uma_chave_nao_gasta_o_limite_da_outra(banco):
    registrar(banco, "atendimento", 6, "1 second")
    reservar_chamada("gestao", banco)


def test_chamada_de_mais_de_um_minuto_nao_conta_no_minuto(banco):
    registrar(banco, "gestao", 6, "61 seconds")
    reservar_chamada("gestao", banco)


def test_limite_do_dia(banco):
    # momento = now(): sempre dentro do dia de hoje, em qualquer horário que o teste rode
    registrar(banco, "gestao", 80, "0 seconds")
    with pytest.raises(LimiteAtingido) as erro:
        reservar_chamada("gestao", banco)
    assert erro.value.periodo == "dia"


def test_o_uso_de_ontem_nao_conta(banco):
    registrar(banco, "gestao", 80, "25 hours")
    reservar_chamada("gestao", banco)


def test_vinte_pedidos_ao_mesmo_tempo_passam_so_seis(banco):
    """Sem a trava, dois pedidos simultâneos veriam a mesma vaga livre."""
    def tentar(_):
        try:
            reservar_chamada("atendimento", banco)
            return True
        except LimiteAtingido:
            return False

    with ThreadPoolExecutor(10) as grupo:
        assert sum(grupo.map(tentar, range(20))) == 6


def test_os_limites_combinados_no_escopo():
    assert LIMITES == {"atendimento": {"minuto": 6, "dia": 120}, "gestao": {"minuto": 6, "dia": 80}}
