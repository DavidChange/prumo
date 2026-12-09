"""Lê data/tickets.csv com pandas e grava os tickets no banco SQLite data/prumo.db."""

import sqlite3
from pathlib import Path

import pandas as pd

# ==============================================================================
# PASSO 1: Definir os caminhos dos arquivos a partir da localização deste script
# ==============================================================================
# __file__ aponta para este script (src/carregar_banco.py).
# .parent sobe para src/ e o segundo .parent sobe para a raiz do projeto (prumo/).
RAIZ_PROJETO = Path(__file__).resolve().parent.parent
CAMINHO_CSV = RAIZ_PROJETO / "data" / "tickets.csv"
CAMINHO_BANCO = RAIZ_PROJETO / "data" / "prumo.db"

# Data de corte: o "hoje" dos dados. Os tickets fictícios vão até 30/11/2026.
# As consultas leem esta data da tabela parametros, em vez de ter a data escrita nelas.
DATA_CORTE = "2026-11-30 23:59:59"

# ==============================================================================
# PASSO 2: Definir os comandos SQL para recriar a tabela tickets
# ==============================================================================
SQL_APAGAR_TABELA = "DROP TABLE IF EXISTS tickets;"

SQL_APAGAR_PARAMETROS = "DROP TABLE IF EXISTS parametros;"

SQL_CRIAR_PARAMETROS = """
CREATE TABLE parametros (
    nome TEXT NOT NULL PRIMARY KEY,
    valor TEXT NOT NULL
);
"""

SQL_CRIAR_TABELA = """
CREATE TABLE tickets (
    ticket_id TEXT NOT NULL PRIMARY KEY,
    cliente_id TEXT NOT NULL,
    tema TEXT NOT NULL,
    canal TEXT NOT NULL,
    prioridade TEXT NOT NULL,
    status TEXT NOT NULL,
    data_abertura TEXT NOT NULL,
    data_resolucao TEXT
);
"""


def carregar_banco() -> None:
    # ==========================================================================
    # PASSO 3: Ler o CSV sem alterar valores (só célula vazia vira ausente)
    # ==========================================================================
    # dtype=str evita que o pandas tente adivinhar tipos das colunas.
    # keep_default_na=False com na_values=[""] faz só "" virar valor ausente.
    df = pd.read_csv(
        CAMINHO_CSV,
        dtype=str,
        keep_default_na=False,
        na_values=[""],
    )
    total_csv = len(df)
    vazios_resolucao_csv = int(df["data_resolucao"].isna().sum())

    # ==========================================================================
    # PASSO 4: Conectar ao banco, recriar a tabela e gravar as linhas do CSV
    # ==========================================================================
    CAMINHO_BANCO.parent.mkdir(parents=True, exist_ok=True)
    conexao = sqlite3.connect(CAMINHO_BANCO)

    try:
        # Apaga a tabela anterior (se existir) para não duplicar linhas ao rodar de novo
        conexao.execute(SQL_APAGAR_TABELA)
        # Cria a tabela nova com as 8 colunas e tipos definidos acima
        conexao.execute(SQL_CRIAR_TABELA)

        # Grava todas as linhas do DataFrame na tabela criada (index=False evita coluna extra)
        df.to_sql("tickets", conexao, if_exists="append", index=False)

        # Recria a tabela parametros e grava a data de corte (lida pelas consultas SQL)
        conexao.execute(SQL_APAGAR_PARAMETROS)
        conexao.execute(SQL_CRIAR_PARAMETROS)
        conexao.execute(
            "INSERT INTO parametros (nome, valor) VALUES (?, ?);",
            ("data_corte", DATA_CORTE),
        )
        # Salva definitivamente as alterações no arquivo do banco
        conexao.commit()

        # ======================================================================
        # PASSO 5: Conferir o resultado direto no banco com consultas SQL
        # ======================================================================
        total_banco = conexao.execute(
            "SELECT COUNT(*) FROM tickets;"
        ).fetchone()[0]

        nulls_banco = conexao.execute(
            "SELECT COUNT(*) FROM tickets WHERE data_resolucao IS NULL;"
        ).fetchone()[0]

        strings_vazias_banco = conexao.execute(
            "SELECT COUNT(*) FROM tickets WHERE data_resolucao = '';"
        ).fetchone()[0]

        texto_nan_banco = conexao.execute(
            "SELECT COUNT(*) FROM tickets WHERE lower(data_resolucao) = 'nan';"
        ).fetchone()[0]

        # Se qualquer conferência falhar, mostra qual falhou e encerra com erro
        if total_banco != total_csv:
            raise ValueError(
                f"Conferência falhou (total de linhas): CSV tem {total_csv}, "
                f"mas a tabela tickets tem {total_banco}."
            )

        if nulls_banco != vazios_resolucao_csv:
            raise ValueError(
                f"Conferência falhou (NULL em data_resolucao): esperado {vazios_resolucao_csv}, "
                f"mas encontrado {nulls_banco}."
            )

        if strings_vazias_banco != 0:
            raise ValueError(
                f"Conferência falhou (string vazia em data_resolucao): esperado 0, "
                f"mas encontrado {strings_vazias_banco}."
            )

        if texto_nan_banco != 0:
            raise ValueError(
                f"Conferência falhou (texto 'nan' em data_resolucao): esperado 0, "
                f"mas encontrado {texto_nan_banco}."
            )
    finally:
        # ======================================================================
        # PASSO 6: Fechar a conexão com o banco (mesmo se acontecer algum erro)
        # ======================================================================
        conexao.close()

    print(f"Banco carregado com sucesso: {CAMINHO_BANCO}")
    print(f"Linhas no CSV: {total_csv} | Linhas na tabela tickets: {total_banco}")
    print(f"Data de corte gravada em parametros: {DATA_CORTE}")
    print(
        f"data_resolucao IS NULL: {nulls_banco} "
        f"(esperado do CSV: {vazios_resolucao_csv})"
    )
    print(
        f"data_resolucao = '': {strings_vazias_banco} | "
        f"lower(data_resolucao) = 'nan': {texto_nan_banco}"
    )


if __name__ == "__main__":
    carregar_banco()
