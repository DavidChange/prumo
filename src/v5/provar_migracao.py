"""Prova que a migração para o Postgres não mudou nada (etapas 1 a 3 da Decisão 2).

    1. Dados: cada campo dos tickets, dos parâmetros e dos trechos (com os vetores) é igual.
    2. Consultas: as 26 de referência da v2 dão a resposta do gabarito.
    3. Busca: os mesmos 3 trechos, na mesma ordem, nas 30 perguntas da v3.

A etapa 4 (o agente, com API) vem depois. Só --gerar-vetores chama a API, uma vez: os vetores
das 30 perguntas ficam gravados e são usados nos dois bancos.

Uso (na raiz do projeto, depois de migrar_banco.py):
    python src/v5/provar_migracao.py --gerar-vetores
    python src/v5/provar_migracao.py
"""

import argparse
import json
import sys
from pathlib import Path

import numpy as np

RAIZ_PROJETO = Path(__file__).resolve().parent.parent.parent
sys.path[:0] = [str(RAIZ_PROJETO / "src" / versao) for versao in ("v2", "v3")]

from avaliar_agente import acertou
from banco import conectar, linhas_simples
from buscar_postgres import buscar_por_vetor
from buscar_trechos import buscar
from indexar_politicas import embeddings_gemini, formatar_pergunta
from migrar_banco import COLUNAS_TICKETS, ler_chroma, ler_sqlite

CAMINHO_PERGUNTAS_V2 = RAIZ_PROJETO / "data" / "v2" / "perguntas.json"
CAMINHO_CONSULTAS = RAIZ_PROJETO / "data" / "v5" / "consultas_postgres.json"
CAMINHO_PERGUNTAS_V3 = RAIZ_PROJETO / "data" / "v3" / "gabarito_v3.json"
CAMINHO_VETORES = RAIZ_PROJETO / "data" / "v5" / "vetores_perguntas.npz"
CAMINHO_RELATORIO = RAIZ_PROJETO / "resultados" / "v5" / "migracao.md"

TOLERANCIA_DISTANCIA = 1e-4  # os bancos arredondam a conta de formas diferentes


# ==============================================================================
# ETAPA 1: Dados
# ==============================================================================
def diferencas(origem: list[tuple], destino: list[tuple]) -> list[str]:
    """Compara linha a linha, campo a campo. Lista vazia = tudo igual."""
    if len(origem) != len(destino):
        return [f"{len(origem)} linhas na origem e {len(destino)} no Postgres"]
    return [
        f"{a[0]}, campo {posicao + 1}: {x!r} virou {y!r}"
        for a, b in zip(origem, destino)
        for posicao, (x, y) in enumerate(zip(a, b, strict=True))
        if x != y
    ]


def conferir_dados(conexao) -> dict:
    tickets, parametros = ler_sqlite()
    trechos = [(t["id"], t["titulo"], t["texto"], t["documento"], t["vetor"]) for t in ler_chroma()]
    tickets_pg = linhas_simples(conexao.execute(f"SELECT {', '.join(COLUNAS_TICKETS)} FROM tickets").fetchall())
    parametros_pg = linhas_simples(conexao.execute("SELECT nome, valor FROM parametros").fetchall())
    trechos_pg = [
        (*linha[:4], [float(np.float32(n)) for n in json.loads(linha[4])])
        for linha in conexao.execute("SELECT id, titulo, texto, documento, vetor::text FROM trechos").fetchall()
    ]
    # a ordenação é feita aqui, e não no banco: cada banco pode ordenar textos de um jeito
    problemas = (diferencas(tickets, sorted(tickets_pg, key=lambda t: t[0]))
                 + diferencas(parametros, sorted(parametros_pg))
                 + diferencas(trechos, sorted(trechos_pg, key=lambda t: t[0])))
    return {"total": f"{len(tickets)} tickets, {len(parametros)} parâmetro(s) e {len(trechos)} trechos",
            "problemas": [p[:200] for p in problemas]}


# ==============================================================================
# ETAPA 2: Consultas
# ==============================================================================
def consultas_de_referencia() -> list[dict]:
    """As do gabarito da v2. As que usam funções do SQLite são trocadas pela versão do Postgres."""
    perguntas = json.loads(CAMINHO_PERGUNTAS_V2.read_text(encoding="utf-8"))
    adaptadas = json.loads(CAMINHO_CONSULTAS.read_text(encoding="utf-8"))
    return [{**p, "sql": adaptadas.get(p["id"], p["sql_referencia"]), "adaptada": p["id"] in adaptadas}
            for p in perguntas if p["tipo"] != "recusa"]


def conferir_consultas(conexao) -> dict:
    problemas, consultas = [], consultas_de_referencia()
    for item in consultas:
        resultado = linhas_simples(conexao.execute(item["sql"]).fetchall())
        if not acertou(item["tipo"], item["resposta_esperada"], resultado):
            problemas.append(f"{item['id']}: esperado {item['resposta_esperada']!r}, veio {resultado[:3]!r}")
    adaptadas = sum(c["adaptada"] for c in consultas)
    return {"total": f"{len(consultas)} consultas ({adaptadas} reescritas para o Postgres)",
            "problemas": problemas}


# ==============================================================================
# ETAPA 3: Busca
# ==============================================================================
def ler_perguntas_v3() -> list[dict]:
    return json.loads(CAMINHO_PERGUNTAS_V3.read_text(encoding="utf-8"))


def gerar_vetores(caminho: Path = CAMINHO_VETORES, gerar_embeddings=embeddings_gemini) -> int:
    perguntas = ler_perguntas_v3()
    vetores = gerar_embeddings([formatar_pergunta(p["mensagem"]) for p in perguntas])
    caminho.parent.mkdir(parents=True, exist_ok=True)
    np.savez_compressed(caminho, ids=[p["id"] for p in perguntas], vetores=np.array(vetores, dtype=np.float32))
    return len(vetores)


def comparar_busca(id_pergunta: str, do_chroma: list[dict], do_postgres: list[dict]) -> str | None:
    """None = os mesmos trechos, na mesma ordem, com a mesma distância e o mesmo texto."""
    ids_chroma, ids_postgres = [t["id"] for t in do_chroma], [t["id"] for t in do_postgres]
    if ids_chroma != ids_postgres:
        return f"{id_pergunta}: Chroma {ids_chroma}, Postgres {ids_postgres}"
    for a, b in zip(do_chroma, do_postgres):
        if abs(a["distancia"] - b["distancia"]) > TOLERANCIA_DISTANCIA:
            return f"{id_pergunta}: distância do {a['id']} era {a['distancia']:.5f} e virou {b['distancia']:.5f}"
        if (a["titulo"], a["texto"]) != (b["titulo"], b["texto"]):
            return f"{id_pergunta}: o texto do {a['id']} mudou"
    return None


def conferir_busca(conexao, caminho: Path = CAMINHO_VETORES) -> dict:
    dados = np.load(caminho)
    vetores = dict(zip(dados["ids"].tolist(), dados["vetores"].tolist()))
    perguntas = ler_perguntas_v3()
    comparacoes = [
        comparar_busca(p["id"],
                       buscar(p["mensagem"], gerar_embeddings=lambda _textos, v=vetores[p["id"]]: [v]),
                       buscar_por_vetor(conexao, vetores[p["id"]]))
        for p in perguntas
    ]
    return {"total": f"{len(perguntas)} perguntas", "problemas": [c for c in comparacoes if c]}


# ==============================================================================
# Relatório
# ==============================================================================
def montar_relatorio(etapas: dict) -> str:
    linhas = ["# v5 — Prova da migração para o Postgres", "",
              "Gerado por `src/v5/provar_migracao.py`.", "",
              "| Etapa | O que foi comparado | Resultado |", "|---|---|---|"]
    for nome, etapa in etapas.items():
        if etapa is None:
            linhas.append(f"| {nome} | — | não rodou: faltam os vetores (`--gerar-vetores`) |")
        else:
            resultado = "tudo igual" if not etapa["problemas"] else f"**{len(etapa['problemas'])} diferença(s)**"
            linhas.append(f"| {nome} | {etapa['total']} | {resultado} |")
    for nome, etapa in etapas.items():
        if etapa and etapa["problemas"]:
            linhas += ["", f"## Diferenças em {nome}", ""] + [f"- {p}" for p in etapa["problemas"]]
    return "\n".join(linhas) + "\n"


def main(argumentos=None) -> int:
    """Devolve 0 só se as três etapas rodaram e deram tudo igual."""
    parser = argparse.ArgumentParser(description="Prova da migração para o Postgres.")
    parser.add_argument("--gerar-vetores", action="store_true", help="chama a API: vetores das 30 perguntas da v3")
    if parser.parse_args(argumentos).gerar_vetores:
        print(f"{gerar_vetores()} vetores gravados em {CAMINHO_VETORES.relative_to(RAIZ_PROJETO)}")
        return 0
    with conectar() as conexao:
        etapas = {
            "1. Dados": conferir_dados(conexao),
            "2. Consultas": conferir_consultas(conexao),
            "3. Busca": conferir_busca(conexao) if CAMINHO_VETORES.exists() else None,
        }
    relatorio = montar_relatorio(etapas)
    CAMINHO_RELATORIO.parent.mkdir(parents=True, exist_ok=True)
    CAMINHO_RELATORIO.write_text(relatorio, encoding="utf-8")
    print(relatorio)
    return 0 if all(e is not None and not e["problemas"] for e in etapas.values()) else 1


if __name__ == "__main__":
    sys.exit(main())
