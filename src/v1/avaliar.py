"""Compara as previsões do modelo com o gabarito e mostra o acerto da v1.

Não chama o Gemini: só lê dois arquivos CSV.
Uso (na raiz do projeto, com o .venv ativo):
    python src/v1/avaliar.py            # avalia o prompt v1
    python src/v1/avaliar.py --prompt v2
"""

import argparse
from pathlib import Path

import pandas as pd

# ==============================================================================
# PASSO 1: Caminhos
# ==============================================================================
RAIZ_PROJETO = Path(__file__).resolve().parent.parent.parent
CAMINHO_GABARITO = RAIZ_PROJETO / "data" / "v1" / "gabarito.csv"
PASTA_RESULTADOS = RAIZ_PROJETO / "resultados" / "v1"

CAMPOS = ["tema", "urgencia", "sentimento"]


# ==============================================================================
# PASSO 2: Juntar gabarito e previsões
# ==============================================================================
def juntar(caminho_previsoes: Path) -> pd.DataFrame:
    """Junta gabarito e previsões pelo id do ticket e marca acerto por campo.

    As colunas do gabarito ganham o final _gab e as do modelo, _mod.
    Resposta inválida (campo vazio) conta como erro, nunca é descartada.
    """
    gabarito = pd.read_csv(CAMINHO_GABARITO, dtype=str).fillna("")
    previsoes = pd.read_csv(caminho_previsoes, dtype=str).fillna("")

    # Conferência: cada ticket do gabarito precisa ter exatamente uma previsão.
    faltando = set(gabarito["id_rotulagem"]) - set(previsoes["id_rotulagem"])
    if faltando:
        raise SystemExit(f"Faltam previsões para {len(faltando)} tickets: {sorted(faltando)[:5]}...")
    if previsoes["id_rotulagem"].duplicated().any():
        raise SystemExit("Há tickets com mais de uma previsão no arquivo.")

    tabela = gabarito.merge(previsoes, on="id_rotulagem", suffixes=("_gab", "_mod"))
    for campo in CAMPOS:
        tabela[f"{campo}_ok"] = tabela[f"{campo}_gab"] == tabela[f"{campo}_mod"]
    return tabela


# ==============================================================================
# PASSO 3: Calcular e mostrar o acerto
# ==============================================================================
def mostrar_acerto(tabela: pd.DataFrame) -> None:
    total = len(tabela)
    invalidas = (tabela["erro"] != "").sum()
    print(f"\nTickets avaliados: {total} | respostas inválidas: {invalidas}")

    print("\n== Acerto geral por campo ==")
    for campo in CAMPOS:
        acertos = tabela[f"{campo}_ok"].sum()
        print(f"{campo:<11} {acertos}/{total} ({acertos / total:.0%})")

    print("\n== Acerto por fonte (os sintéticos tendem a ser mais fáceis) ==")
    por_fonte = tabela.groupby("fonte")[[f"{c}_ok" for c in CAMPOS]].agg(["sum", "count"])
    for fonte in por_fonte.index:
        partes = []
        for campo in CAMPOS:
            acertos = por_fonte.loc[fonte, (f"{campo}_ok", "sum")]
            n = por_fonte.loc[fonte, (f"{campo}_ok", "count")]
            partes.append(f"{campo} {acertos}/{n}")
        print(f"{fonte:<10} " + " | ".join(partes))

    print("\n== Acerto de tema, por tema do gabarito ==")
    por_tema = tabela.groupby("tema_gab")["tema_ok"].agg(["sum", "count"])
    for tema, linha in por_tema.iterrows():
        print(f"{tema:<20} {linha['sum']}/{linha['count']}")

    # Tabela de confusão: linhas = gabarito, colunas = modelo.
    # Os números fora da diagonal são os erros: "o modelo disse X quando era Y".
    for campo in ["tema", "urgencia", "sentimento"]:
        print(f"\n== Confusão de {campo} (linha = gabarito, coluna = modelo) ==")
        print(pd.crosstab(tabela[f"{campo}_gab"], tabela[f"{campo}_mod"]))


# ==============================================================================
# PASSO 4: Listar os erros mais comuns e gravar todos os erros
# ==============================================================================
def listar_erros(tabela: pd.DataFrame, caminho_erros: Path) -> None:
    linhas = []
    for campo in CAMPOS:
        errados = tabela[~tabela[f"{campo}_ok"]]
        for _, t in errados.iterrows():
            linhas.append({
                "id_rotulagem": t["id_rotulagem"],
                "fonte": t["fonte"],
                "campo": campo,
                "gabarito": t[f"{campo}_gab"],
                "modelo": t[f"{campo}_mod"] or "INVÁLIDA",
                "duvida": t["duvida"],
                "texto": t["texto"],
            })
    erros = pd.DataFrame(linhas)
    erros.to_csv(caminho_erros, index=False)

    print("\n== Erros mais comuns (campo: gabarito -> modelo) ==")
    if erros.empty:
        print("nenhum erro")
        return
    contagem = erros.groupby(["campo", "gabarito", "modelo"]).size().sort_values(ascending=False)
    for (campo, gab, mod), n in contagem.head(8).items():
        print(f"{n}x  {campo}: {gab} -> {mod}")
    print(f"\nTodos os {len(erros)} erros gravados em {caminho_erros.relative_to(RAIZ_PROJETO)}")


# ==============================================================================
# PASSO 5: Rodar
# ==============================================================================
if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Avalia as previsões contra o gabarito.")
    parser.add_argument("--prompt", default="v1", help="versão do prompt a avaliar (ex.: v1, v2)")
    args = parser.parse_args()

    caminho_previsoes = PASTA_RESULTADOS / f"previsoes_prompt_{args.prompt}.csv"
    caminho_erros = PASTA_RESULTADOS / f"erros_prompt_{args.prompt}.csv"

    tabela = juntar(caminho_previsoes)
    mostrar_acerto(tabela)
    listar_erros(tabela, caminho_erros)
