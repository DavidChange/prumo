"""Testes da migração para o Postgres (sem API).

Os que precisam do banco criam um esquema separado e o apagam no final: as tabelas de verdade
não são tocadas. Sem o Postgres no ar, eles são pulados, e o pytest mostra quantos.
"""

import json
import subprocess
import sys
import uuid
from datetime import date, datetime
from decimal import Decimal
from pathlib import Path

import psycopg
import pytest

import provar_migracao
from avaliar_agente import acertou
from banco import ENDERECO_LOCAL, linhas_simples, valor_simples
from buscar_postgres import buscar_no_postgres, buscar_por_vetor
from migrar_banco import gravar_tickets, gravar_trechos, para_data, vetor_em_texto
from provar_migracao import comparar_busca, consultas_de_referencia, diferencas, montar_relatorio

RAIZ_PROJETO = Path(__file__).resolve().parent.parent.parent

TICKETS = [
    ("TKT-1", "CLI-1", "pix", "email", "alta", "resolvido", "2026-11-01 10:00:00", "2026-11-01 12:30:00"),
    ("TKT-2", "CLI-1", "pix", "email", "alta", "aberto", "2026-11-02 10:00:00", None),
]
PARAMETROS = [("data_corte", "2026-11-30 23:59:59")]
# distâncias da pergunta (1, 1, 0, 0), à mão: A = 0; B = 0,5; C = 1
TRECHOS = [
    {"id": "A", "titulo": "Item A", "texto": "pix golpe", "documento": "t.md", "vetor": [1, 1, 0, 0]},
    {"id": "B", "titulo": "Item B", "texto": "pix engano", "documento": "t.md", "vetor": [1, 0, 1, 0]},
    {"id": "C", "titulo": "Item C", "texto": "saque", "documento": "t.md", "vetor": [0, 0, 0, 1]},
]


@pytest.fixture
def conexao():
    """Sempre o banco local, nunca o DATABASE_URL: um teste não pode mexer no Neon."""
    try:
        conexao = psycopg.connect(ENDERECO_LOCAL, connect_timeout=2)
    except psycopg.OperationalError:
        pytest.skip("Postgres local fora do ar (docker compose up -d)")
    esquema = f"teste_{uuid.uuid4().hex}"
    conexao.execute("CREATE EXTENSION IF NOT EXISTS vector")
    conexao.execute(f"CREATE SCHEMA {esquema}")
    conexao.execute(f"SET search_path TO {esquema}, public")
    yield conexao
    conexao.rollback()  # nada foi confirmado: o esquema some junto
    conexao.close()


# ------------------------------------------------------------------------------
# Conversão de tipos
# ------------------------------------------------------------------------------
@pytest.mark.parametrize("entrada, esperado", [
    (Decimal("39.6"), 39.6),
    (Decimal("35"), 35),
    (date(2026, 11, 12), "2026-11-12"),
    (datetime(2026, 11, 12, 8, 5, 0), "2026-11-12 08:05:00"),
    (None, None),
    ("pix", "pix"),
])
def test_valor_simples(entrada, esperado):
    assert valor_simples(entrada) == esperado
    assert type(valor_simples(entrada)) is type(esperado)


def test_sem_converter_o_avaliador_da_v2_erraria():
    cru = [(Decimal("39.6"),)]
    assert not acertou("base_v0", 39.6, cru)
    assert acertou("base_v0", 39.6, linhas_simples(cru))


def test_data_em_outro_formato_da_erro():
    with pytest.raises(ValueError):
        para_data("07/12/2026")


# ------------------------------------------------------------------------------
# As comparações enxergam diferenças (senão "tudo igual" não provaria nada)
# ------------------------------------------------------------------------------
def test_diferencas_vazia_quando_igual():
    assert diferencas(TICKETS, list(TICKETS)) == []


def test_diferencas_mostra_o_campo_que_mudou():
    mudado = [TICKETS[0], (*TICKETS[1][:2], "cartao", *TICKETS[1][3:])]
    assert diferencas(TICKETS, mudado) == ["TKT-2, campo 3: 'pix' virou 'cartao'"]


def test_diferencas_mostra_linha_faltando():
    assert diferencas(TICKETS, TICKETS[:1]) == ["2 linhas na origem e 1 no Postgres"]


def achado(id_, distancia=0.1, texto="x"):
    return {"id": id_, "titulo": "t", "texto": texto, "distancia": distancia}


def test_comparar_busca():
    assert comparar_busca("P01", [achado("A"), achado("B")], [achado("A"), achado("B")]) is None
    assert "Chroma ['A', 'B']" in comparar_busca("P01", [achado("A"), achado("B")], [achado("B"), achado("A")])
    assert "distância" in comparar_busca("P01", [achado("A", 0.1)], [achado("A", 0.2)])
    assert "texto" in comparar_busca("P01", [achado("A")], [achado("A", texto="y")])


def test_relatorio_nao_chama_de_igual_o_que_nao_rodou():
    relatorio = montar_relatorio({"3. Busca": None})
    assert "não rodou" in relatorio and "tudo igual" not in relatorio


def test_consultas_do_postgres():
    consultas = consultas_de_referencia()
    assert len(consultas) == 26
    assert not [c["id"] for c in consultas if "julianday" in c["sql"] or "strftime" in c["sql"]]
    adaptadas = json.loads(provar_migracao.CAMINHO_CONSULTAS.read_text(encoding="utf-8"))
    assert set(adaptadas) <= {c["id"] for c in consultas}  # um id digitado errado não seria usado


# ------------------------------------------------------------------------------
# Com o Postgres
# ------------------------------------------------------------------------------
def test_gravar_duas_vezes_nao_duplica(conexao):
    for _ in range(2):
        gravar_tickets(conexao, TICKETS, PARAMETROS)
        gravar_trechos(conexao, TRECHOS, dimensoes=4)
    assert conexao.execute("SELECT COUNT(*) FROM tickets").fetchone() == (2,)
    assert conexao.execute("SELECT COUNT(*) FROM trechos").fetchone() == (3,)


def test_datas_voltam_iguais_e_resolucao_vazia_continua_vazia(conexao):
    gravar_tickets(conexao, TICKETS, PARAMETROS)
    voltou = linhas_simples(conexao.execute("SELECT * FROM tickets ORDER BY ticket_id").fetchall())
    assert voltou == TICKETS


def test_busca_com_distancias_calculadas_a_mao(conexao):
    gravar_trechos(conexao, TRECHOS, dimensoes=4)
    achados = buscar_por_vetor(conexao, [1, 1, 0, 0])
    assert [t["id"] for t in achados] == ["A", "B", "C"]
    assert [t["distancia"] for t in achados] == pytest.approx([0, 0.5, 1], abs=1e-6)
    assert len(buscar_por_vetor(conexao, [1, 1, 0, 0], k=2)) == 2


def test_busca_devolve_os_mesmos_campos_da_v3(conexao):
    gravar_trechos(conexao, TRECHOS, dimensoes=4)
    recebidos = []

    def embeddings_de_mentira(textos):
        recebidos.extend(textos)
        return [[1, 1, 0, 0]]

    primeiro = buscar_no_postgres("oi", gerar_embeddings=embeddings_de_mentira, conexao=conexao)[0]
    assert set(primeiro) == {"id", "titulo", "texto", "documento", "distancia"}
    assert recebidos == ["task: question answering | query: oi"]


def test_vetor_volta_identico(conexao):
    original = [0.1234567, -0.00001234, 0.5, 1.0]
    texto = conexao.execute("SELECT %s::vector::text", (vetor_em_texto(original),)).fetchone()[0]
    assert json.loads(texto) == pytest.approx(original, rel=1e-6)


# ------------------------------------------------------------------------------
# A API da v5 não pode precisar do Chroma
# ------------------------------------------------------------------------------
def test_defesa_e_busca_nova_nao_carregam_o_chroma():
    """Num Python novo, porque neste o Chroma já pode ter sido carregado por outro teste."""
    codigo = (
        "import sys; sys.path[:0] = ['src/v1', 'src/v2', 'src/v3', 'src/v4', 'src/v5'];"
        "import defesa, buscar_postgres; sys.exit('chromadb' in sys.modules)"
    )
    assert subprocess.run([sys.executable, "-c", codigo], cwd=RAIZ_PROJETO).returncode == 0
