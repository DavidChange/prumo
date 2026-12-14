"""Testes da leitura das políticas (sem API)."""

import shutil

import pytest

from ler_politicas import PASTA_POLITICAS, PREFIXO_POR_ARQUIVO, ler_politicas


@pytest.fixture(scope="module")
def trechos():
    return ler_politicas()


def test_saem_40_trechos(trechos):
    assert len(trechos) == 40  # 4 documentos x 10 itens, como aprovado em 14/12


def test_ids_nao_se_repetem(trechos):
    ids = [t["id"] for t in trechos]
    assert len(ids) == len(set(ids))


def test_nenhum_trecho_vazio(trechos):
    assert all(t["titulo"] and t["texto"] for t in trechos)


def test_prefixo_do_id_bate_com_o_arquivo(trechos):
    for t in trechos:
        assert t["id"].startswith(PREFIXO_POR_ARQUIVO[t["documento"]] + "-")


def test_texto_do_trecho_nao_inclui_o_item_seguinte(trechos):
    # CON-02 (crédito, 90 dias) e CON-03 (débito, 30 dias) são vizinhos no arquivo
    con02 = next(t for t in trechos if t["id"] == "CON-02")
    assert "90 dias" in con02["texto"]
    assert "30 dias" not in con02["texto"]


def test_titulo_fora_do_padrao_gera_erro(tmp_path):
    for nome in PREFIXO_POR_ARQUIVO:
        shutil.copy(PASTA_POLITICAS / nome, tmp_path / nome)
    arquivo = tmp_path / "tarifas.md"
    arquivo.write_text(
        arquivo.read_text(encoding="utf-8") + "\n## TAR-11 Sem travessão\nTexto.\n",
        encoding="utf-8",
    )
    with pytest.raises(ValueError, match="fora do padrão"):
        ler_politicas(tmp_path)
