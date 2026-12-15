"""Testes da suíte de avaliação v1–v3 (sem API e sem enviar nada ao LangFuse)."""

import json
import sqlite3

import pandas as pd
import pytest

import observabilidade
import suite_avaliacao
from suite_avaliacao import (
    PUBLICADOS,
    ModeloComPausa,
    calcular_notas,
    caminhos_da_rodada,
    main,
    montar_resumo,
    rodar_v1,
    rodar_v2,
    rodar_v3,
)


@pytest.fixture(autouse=True)
def sem_langfuse(monkeypatch):
    """Garante que nenhum teste mande traces, mesmo com as chaves no .env do Mac."""
    monkeypatch.delenv("LANGFUSE_PUBLIC_KEY", raising=False)
    monkeypatch.delenv("LANGFUSE_SECRET_KEY", raising=False)
    monkeypatch.setattr(observabilidade, "_cliente_padrao", None)


def modelo(funcao):
    return ModeloComPausa("teste", funcao=funcao, pausa=0)


# ------------------------------------------------------------------------------
# Modo rápido: reproduz exatamente os números publicados (números fixos de propósito)
# ------------------------------------------------------------------------------
@pytest.fixture(scope="module")
def notas_publicadas():
    return calcular_notas(PUBLICADOS)


def test_v1_publicada(notas_publicadas):
    v1 = notas_publicadas["v1"]
    assert (v1["tema"], v1["urgencia"], v1["sentimento"], v1["total"], v1["invalidas"]) == (99, 91, 92, 100, 0)


def test_v2_publicada(notas_publicadas):
    assert (notas_publicadas["v2"]["acertos"], notas_publicadas["v2"]["total"]) == (30, 30)


def test_v3_publicada(notas_publicadas):
    david = notas_publicadas["v3"]["David"]
    assert david["busca_top3"] == (17, 18)
    assert david["citacao_certa"] == (17, 18)
    assert david["numeros_ok"] == (11, 12)
    assert david["nao_encontrei_ok"] == (6, 6)
    assert notas_publicadas["v3"]["Claude"]["busca_top3"] == (6, 6)


def test_resumo_traz_os_numeros(notas_publicadas):
    resumo = montar_resumo(notas_publicadas, "publicadas")
    assert "| v1 | Tema | 99 de 100 |" in resumo
    assert "| v2 | Acerto geral | 30 de 30 |" in resumo
    assert "| v3 (David) | Busca: IDs esperados no top-3 | 17 de 18 |" in resumo


# ------------------------------------------------------------------------------
# Modo completo, com modelo de mentira e poucos itens
# ------------------------------------------------------------------------------
RESPOSTA_V1 = json.dumps({"tema": "pix", "urgencia": "baixa", "sentimento": "neutro"})


def test_v1_grava_no_formato_da_v1_e_retoma(tmp_path):
    caminho = tmp_path / "v1_previsoes.csv"
    chamadas = []
    falso = modelo(lambda p, e=None: chamadas.append(p) or RESPOSTA_V1)
    assert rodar_v1(caminho, falso, limite=2) == 2
    tabela = pd.read_csv(caminho, dtype=str).fillna("")
    assert list(tabela.columns) == ["id_rotulagem", "tema", "urgencia", "sentimento", "erro"]
    assert list(tabela["tema"]) == ["pix", "pix"]
    assert rodar_v1(caminho, falso, limite=2) == 0  # retomada: nada a refazer
    assert len(chamadas) == 2


def test_v1_resposta_invalida_vira_erro(tmp_path):
    caminho = tmp_path / "v1_previsoes.csv"
    rodar_v1(caminho, modelo(lambda p, e=None: "não é json"), limite=1)
    linha = pd.read_csv(caminho, dtype=str).fillna("").iloc[0]
    assert linha["tema"] == "" and "JSON" in linha["erro"]


def test_v1_usa_o_prompt_vencedor_da_v1(tmp_path):
    from classificar import PROMPTS
    recebidos = []
    rodar_v1(tmp_path / "v1.csv", modelo(lambda p, e=None: recebidos.append(p) or RESPOSTA_V1), limite=1)
    gabarito = pd.read_csv(suite_avaliacao.GABARITO_V1, dtype=str)
    assert recebidos[0] == PROMPTS["v2"].format(texto=gabarito.iloc[0]["texto"])


@pytest.fixture
def banco(tmp_path):
    caminho = tmp_path / "teste.db"
    conexao = sqlite3.connect(caminho)
    conexao.execute("CREATE TABLE tickets (ticket_id TEXT, tema TEXT)")
    conexao.execute("CREATE TABLE parametros (nome TEXT, valor TEXT)")
    conexao.commit()
    conexao.close()
    return caminho


def test_v2_grava_respostas_e_conta_chamadas(tmp_path, banco):
    caminho = tmp_path / "v2_respostas.jsonl"
    recusa = modelo(lambda p, e=None: json.dumps({"recusa": "não sei"}) if e else "Não sei responder.")
    feitas = rodar_v2(caminho, recusa, caminho_banco=banco, limite_conversas=2)
    linhas = [json.loads(l) for l in caminho.read_text(encoding="utf-8").splitlines()]
    assert feitas == len(linhas) >= 2
    assert set(linhas[0]) == {"id", "conversa", "pergunta", "sql", "resultado", "recusa",
                              "texto", "tentativas", "chamadas"}
    assert linhas[0]["recusa"] == "não sei"


def test_v3_grava_respostas_e_retoma(tmp_path):
    caminho = tmp_path / "v3_respostas.jsonl"
    trechos = [{"id": "TAR-10", "titulo": "Extrato", "texto": "R$ 5,00", "documento": "t.md", "distancia": 0.1}]
    resposta = json.dumps({"encontrou": True, "resposta": "Custa R$ 5,00.", "ids_citados": ["TAR-10"]})
    falso = modelo(lambda p, e=None: resposta)
    assert rodar_v3(caminho, falso, buscar_trechos=lambda m: trechos, limite=2) == 2
    linhas = [json.loads(l) for l in caminho.read_text(encoding="utf-8").splitlines()]
    assert linhas[0]["trechos"] == [{"id": "TAR-10", "distancia": 0.1}]
    assert linhas[0]["valida"] is True
    assert rodar_v3(caminho, falso, buscar_trechos=lambda m: trechos, limite=2) == 0


# ------------------------------------------------------------------------------
# Linha de comando
# ------------------------------------------------------------------------------
def test_completo_exige_rodada():
    with pytest.raises(SystemExit, match="precisa de --rodada"):
        main(["--completo"])


def test_rodada_grava_resumo_na_pasta_da_rodada(tmp_path):
    caminhos = caminhos_da_rodada("teste", tmp_path)
    caminhos["v1"].parent.mkdir(parents=True)
    for versao in ("v1", "v2", "v3"):  # copia as respostas publicadas como se fossem uma rodada
        caminhos[versao].write_bytes(PUBLICADOS[versao].read_bytes())
    main(["--rodada", "teste"], pasta_base=tmp_path)
    assert "| v2 | Acerto geral | 30 de 30 |" in (tmp_path / "teste" / "resumo.md").read_text(encoding="utf-8")
