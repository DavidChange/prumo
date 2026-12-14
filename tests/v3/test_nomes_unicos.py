"""Teste-guarda: nenhum arquivo .py pode ter o mesmo nome em versões diferentes.

O pytest.ini junta src/v1, src/v2 e src/v3 no mesmo caminho de importação. Com dois
avaliar.py, o import carregaria o da versão errada sem dar erro.
"""

from collections import defaultdict
from pathlib import Path

RAIZ_PROJETO = Path(__file__).resolve().parent.parent.parent


def nomes_repetidos(pastas_base: list[str]) -> dict:
    onde_aparece = defaultdict(list)
    for base in pastas_base:
        for arquivo in sorted((RAIZ_PROJETO / base).glob("v*/*.py")):
            onde_aparece[arquivo.name].append(str(arquivo.relative_to(RAIZ_PROJETO)))
    return {nome: caminhos for nome, caminhos in onde_aparece.items() if len(caminhos) > 1}


def test_nenhum_nome_repetido_em_src():
    assert nomes_repetidos(["src"]) == {}


def test_nenhum_nome_repetido_em_tests():
    assert nomes_repetidos(["tests"]) == {}


def test_a_guarda_enxerga_as_tres_versoes():
    # se o glob parasse de achar arquivos, os dois testes acima passariam sem conferir nada
    versoes = {p.parent.name for p in (RAIZ_PROJETO / "src").glob("v*/*.py")}
    assert {"v1", "v2", "v3"} <= versoes
