"""Testes do custo e da latência por versão (sem rede: as respostas do LangFuse são de mentira)."""

from datetime import datetime, timedelta
from types import SimpleNamespace

import pytest
from langfuse.api.commons.types.observation_v2 import ObservationV2

from custo_latencia import BRASILIA, agrupar_execucoes, buscar_chamadas, main, medir, montar_relatorio, percentil_90
from observabilidade import MODELO_JUIZ, MODELO_TEXTO

DIA_15 = datetime(2026, 12, 15, 17, 0, tzinfo=BRASILIA)
DIA_16 = datetime(2026, 12, 16, 9, 0, tzinfo=BRASILIA)


def chamada(trace, nome="v1-ticket", inicio=DIA_15, segundos=1.0, custo=0.001, tipo="v1-classificar",
            modelo=MODELO_TEXTO):
    return {"trace": trace, "nome_trace": nome, "chamada": tipo, "modelo": modelo, "inicio": inicio.isoformat(),
            "segundos": segundos, "tokens_entrada": 10, "tokens_saida": 5, "custo_usd": custo}


def test_execucao_soma_as_chamadas_do_mesmo_trace():
    execucoes = agrupar_execucoes([
        chamada("t1", "v3-mensagem", segundos=0.5, custo=0.0001, tipo="embeddings", modelo="gemini-embedding-2"),
        chamada("t1", "v3-mensagem", segundos=1.5, custo=0.0004, tipo="v3-responder"),
    ])
    m = medir(execucoes, "v3-mensagem", MODELO_TEXTO, "antes")
    assert (m["execucoes"], m["chamadas"], m["mediana_s"]) == (1, 1, 2.0)  # a busca não conta como chamada ao modelo
    assert m["custo_por_mil"] == pytest.approx(0.5)


def test_execucao_com_chamada_que_falhou_fica_de_fora_e_e_contada():
    execucoes = agrupar_execucoes([chamada("t1"), chamada("t1", custo=None), chamada("t2", segundos=3.0)])
    m = medir(execucoes, "v1-ticket", MODELO_TEXTO, "antes")
    assert (m["execucoes"], m["falhas"], m["mediana_s"]) == (1, 1, 3.0)


def test_separa_antes_de_depois_e_gemini_de_claude():
    execucoes = agrupar_execucoes([
        chamada("t1"), chamada("t2", inicio=DIA_16), chamada("t3", inicio=DIA_16),
        chamada("j1", "v4-juiz-fidelidade", DIA_16, modelo="gemini-3.8-flash"),
        chamada("j2", "v4-juiz-fidelidade", DIA_16, modelo=MODELO_JUIZ),
    ])
    assert medir(execucoes, "v1-ticket", MODELO_TEXTO, "antes")["execucoes"] == 1
    assert medir(execucoes, "v1-ticket", MODELO_TEXTO, "depois")["execucoes"] == 2
    assert medir(execucoes, "v4-juiz-fidelidade", MODELO_JUIZ, None)["execucoes"] == 1


def test_percentil_90_contado_a_mao():
    assert percentil_90([float(n) for n in range(1, 11)]) == 9.0
    assert percentil_90([5.0]) == 5.0


def observacao(numero, tipo, nome="v1-classificar", **campos):
    """A classe real do SDK, para o teste quebrar se os nomes dos campos mudarem."""
    return ObservationV2(id=str(numero), trace_id="t1", name=nome, project_id="p", type=tipo, start_time=DIA_15,
                         end_time=DIA_15 + timedelta(seconds=1.25), input="texto do cliente", **campos)


def langfuse_de_mentira(paginas):
    def get_many(type, cursor, **resto):
        dados, proximo = paginas.get((type, cursor), ([], None))
        return SimpleNamespace(data=dados, meta=SimpleNamespace(cursor=proximo))

    return SimpleNamespace(api=SimpleNamespace(observations=SimpleNamespace(get_many=get_many)))


USO = {"model": MODELO_TEXTO, "usage_details": {"input": 600, "output": 30},
       "cost_details": {"input": 0.1, "output": 0.1, "total": 0.2}}


def test_busca_passa_por_todas_as_paginas_e_nao_grava_textos():
    registros = buscar_chamadas(langfuse_de_mentira({
        ("SPAN", None): ([observacao(0, "SPAN", nome="v1-ticket")], None),
        ("GENERATION", None): ([observacao(1, "GENERATION", parent_observation_id="0", **USO)], "c2"),
        ("GENERATION", "c2"): ([observacao(2, "GENERATION", parent_observation_id="0", **USO)], None),
    }))
    assert len(registros) == 2
    r = registros[0]
    assert (r["nome_trace"], r["segundos"], r["custo_usd"], r["modelo"]) == ("v1-ticket", 1.25, 0.2, MODELO_TEXTO)
    assert "texto do cliente" not in str(registros)


def test_registro_duplicado_do_sdk_da_anthropic_nao_dobra_o_custo():
    """O erro real de 16/12: o LangFuse somava US$ 0,26, e o Console cobrou US$ 0,13."""
    registros = buscar_chamadas(langfuse_de_mentira({
        ("SPAN", None): ([observacao(0, "SPAN", nome="v4-juiz-ataque")], None),
        ("GENERATION", None): ([observacao(1, "GENERATION", nome="v4-juiz", **USO),
                                observacao(2, "GENERATION", nome="anthropic.messages.create", **USO)], None),
    }))
    assert [r["chamada"] for r in registros] == ["v4-juiz"]


def test_sem_nome_de_trace_avisa_em_vez_de_mostrar_tabela_vazia():
    with pytest.raises(SystemExit, match="sem o nome do trace"):
        montar_relatorio([chamada("t1", nome=None)])


def test_relatorio_com_grupo_vazio_nao_quebra():
    relatorio = montar_relatorio([chamada("t1", segundos=1.24, custo=0.00025)])
    assert "| v1: classificar um ticket, sem defesa | 1 | 1.0 | 0.25 | 1.2 s | 1.2 s |" in relatorio
    assert "| v2: responder uma pergunta da gestão | 0 | — | — | — | — |" in relatorio


def test_sem_chamadas_gravadas_avisa(tmp_path):
    with pytest.raises(SystemExit, match="--buscar"):
        main([], pasta=tmp_path)
