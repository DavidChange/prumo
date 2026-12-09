"""Calcula a mediana e a média de horas corridas de resolução por tema (Pergunta 4 da v0)."""

import sqlite3
from pathlib import Path

import pandas as pd

# ==============================================================================
# PASSO 1: Definir os caminhos dos arquivos a partir da localização deste script
# ==============================================================================
# __file__ aponta para este script (src/p4_mediana_resolucao.py).
# .parent sobe para src/ e o segundo .parent sobe para a raiz do projeto (prumo/).
RAIZ_PROJETO = Path(__file__).resolve().parent.parent
CAMINHO_BANCO = RAIZ_PROJETO / "data" / "prumo.db"
CAMINHO_SQL = RAIZ_PROJETO / "sql" / "p4_horas_resolucao.sql"

# True com os dados fictícios da v0. Mude para False ao usar dados reais:
# os tickets do oráculo só existem nos dados fictícios.
CONFERIR_ORACULO = True

# Casos extremos (outliers) do oráculo data/casos_plantados.md para conferência
OUTLIERS_ESPERADOS = {
    "TKT-0024": 360.0,
    "TKT-0075": 480.0,
    "TKT-0086": 240.0,
}


def calcular_mediana_resolucao() -> None:
    # ==========================================================================
    # PASSO 2: Ler a consulta SQL do arquivo e executar no banco SQLite
    # ==========================================================================
    consulta_sql = CAMINHO_SQL.read_text(encoding="utf-8")
    conexao = sqlite3.connect(CAMINHO_BANCO)

    try:
        # Executa a consulta SQL e carrega o resultado em uma tabela do pandas
        df = pd.read_sql_query(consulta_sql, conexao)

        # Consulta de conferência: total de tickets resolvidos direto na tabela
        total_resolvidos_banco = conexao.execute(
            "SELECT COUNT(*) FROM tickets WHERE status = 'resolvido';"
        ).fetchone()[0]
    finally:
        # ======================================================================
        # PASSO 3: Fechar a conexão com o banco (mesmo se acontecer algum erro)
        # ======================================================================
        conexao.close()

    # ==========================================================================
    # PASSO 4: Conferir os dados antes de calcular mediana e média
    # ==========================================================================
    total_consulta = len(df)
    if total_consulta != total_resolvidos_banco:
        raise ValueError(
            f"Conferência falhou (total de resolvidos): consulta trouxe {total_consulta}, "
            f"mas o banco tem {total_resolvidos_banco}."
        )

    horas_nulas = int(df["horas"].isna().sum())
    if horas_nulas != 0:
        raise ValueError(
            f"Conferência falhou (horas vazias/NULL): esperado 0, "
            f"mas encontrado {horas_nulas}."
        )

    horas_negativas = int((df["horas"] < 0).sum())
    if horas_negativas != 0:
        raise ValueError(
            f"Conferência falhou (horas negativas): esperado 0, "
            f"mas encontrado {horas_negativas}."
        )

    # Confere cada caso extremo (outlier) contra o valor esperado no oráculo.
    # Só roda com dados fictícios (CONFERIR_ORACULO = True); se faltar ticket, para com erro.
    if CONFERIR_ORACULO:
        horas_por_ticket = df.set_index("ticket_id")["horas"]
        for ticket_id, horas_esperadas in OUTLIERS_ESPERADOS.items():
            if ticket_id not in horas_por_ticket.index:
                raise ValueError(
                    f"Conferência falhou (oráculo): ticket {ticket_id} não encontrado na consulta."
                )
            horas_encontradas = float(horas_por_ticket[ticket_id])
            if round(horas_encontradas, 1) != horas_esperadas:
                raise ValueError(
                    f"Conferência falhou (oráculo {ticket_id}): esperado {horas_esperadas}h, "
                    f"mas encontrado {round(horas_encontradas, 1)}h."
                )

    # ==========================================================================
    # PASSO 5: Agrupar por tema e calcular quantidade, mediana e média de horas
    # ==========================================================================
    resumo = (
        df.groupby("tema", as_index=False)
        .agg(
            tickets=("horas", "count"),
            mediana_horas=("horas", "median"),
            media_horas=("horas", "mean"),
        )
        .sort_values("mediana_horas", ascending=False)
    )
    resumo["mediana_horas"] = resumo["mediana_horas"].round(1)
    resumo["media_horas"] = resumo["media_horas"].round(1)

    print("Conferências OK:")
    print(f"- Tickets resolvidos: {total_consulta} (banco: {total_resolvidos_banco})")
    print(f"- Horas vazias (NULL): {horas_nulas} | Horas negativas: {horas_negativas}")
    if CONFERIR_ORACULO:
        print("- Outliers do oráculo: TKT-0024=360.0h, TKT-0075=480.0h, TKT-0086=240.0h")
    else:
        print("- Conferência do oráculo desligada (dados reais)")
    print()
    print("Tempo de resolução por tema (horas corridas, só tickets resolvidos):")
    print(resumo.to_string(index=False))


if __name__ == "__main__":
    calcular_mediana_resolucao()
