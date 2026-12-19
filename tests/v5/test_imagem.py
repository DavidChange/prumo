"""Testes do que vai para a imagem da API (sem Docker)."""

import gzip
import subprocess
import sys
from pathlib import Path

from gerar_carga import CAMINHO_CARGA, inserir, montar_carga

RAIZ_PROJETO = Path(__file__).resolve().parent.parent.parent


def versoes(arquivo):
    linhas = (RAIZ_PROJETO / arquivo).read_text(encoding="utf-8").splitlines()
    return {linha for linha in linhas if linha and not linha.startswith("#")}


def test_versoes_da_api_sao_as_mesmas_do_projeto():
    assert versoes("requirements-api.txt") <= versoes("requirements.txt")


def test_api_nao_carrega_chroma_nem_pytest():
    codigo = ("import sys; sys.path[:0] = ['src/v1', 'src/v2', 'src/v3', 'src/v4', 'src/v5']; import api;"
              "sys.exit(bool({'chromadb', 'pytest', 'mcp'} & set(sys.modules)))")
    assert subprocess.run([sys.executable, "-c", codigo], cwd=RAIZ_PROJETO).returncode == 0


def test_imagem_so_leva_o_codigo():
    liberados = [linha for linha in (RAIZ_PROJETO / ".dockerignore").read_text(encoding="utf-8").splitlines()
                 if linha.startswith("!")]
    assert liberados == ["!requirements-api.txt", "!src"]
    assert list((RAIZ_PROJETO / "src").rglob(".env*")) == []


def test_carga_escapa_aspas():
    assert inserir("t", [("d'água", None)]) == "INSERT INTO t VALUES\n('d''água', NULL)"
    assert "CREATE EXTENSION" in montar_carga([("a",)], [("b",)], [])


def test_carga_gravada_tem_os_dados_e_nenhuma_chave():
    carga = gzip.decompress(CAMINHO_CARGA.read_bytes()).decode("utf-8")
    assert carga.count("'TKT-") == 200
    assert "AIza" not in carga and "neon.tech" not in carga
