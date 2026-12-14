"""Roda o agente da v2 nas 30 perguntas de avaliação (CHAMA A API do Gemini).

Grava uma linha por pergunta em resultados/v2/respostas.jsonl. Pode ser interrompido:
ao rodar de novo, pula as conversas já completas e refaz as incompletas inteiras
(a memória de uma conversa não sobrevive ao fim do programa).
Uso (na raiz do projeto, com o .venv ativo):
    caffeinate -i python src/v2/rodar_avaliacao.py
"""

import json
import time
from pathlib import Path

from agente import CAMINHO_BANCO, chamar_gemini, construir_agente, perguntar
from avaliar_agente import CAMINHO_PERGUNTAS, CAMINHO_RESPOSTAS, ler_respostas
from guardrail import abrir_conexao_leitura

PAUSA_SEGUNDOS = 4.5  # antes de cada chamada: no máximo ~13 por minuto (o limite gratuito é 15)


class ModeloComPausa:
    """Embrulha o Gemini: espera antes de cada chamada e conta quantas foram feitas."""

    def __init__(self):
        self.chamadas = 0

    def __call__(self, prompt, esquema=None):
        time.sleep(PAUSA_SEGUNDOS)
        self.chamadas += 1
        return chamar_gemini(prompt, esquema)


def agrupar_por_conversa(perguntas: list) -> dict:
    """Mantém a ordem do arquivo: a pergunta-mãe vem antes da continuação na mesma conversa."""
    conversas = {}
    for p in perguntas:
        conversas.setdefault(p["conversa"], []).append(p)
    return conversas


def main() -> None:
    perguntas = json.loads(CAMINHO_PERGUNTAS.read_text(encoding="utf-8"))
    CAMINHO_RESPOSTAS.parent.mkdir(parents=True, exist_ok=True)
    ja_feitas = ler_respostas(CAMINHO_RESPOSTAS) if CAMINHO_RESPOSTAS.exists() else {}

    conexao = abrir_conexao_leitura(str(CAMINHO_BANCO))
    modelo = ModeloComPausa()
    agente = construir_agente(conexao, modelo)

    for conversa, itens in agrupar_por_conversa(perguntas).items():
        if all(p["id"] in ja_feitas for p in itens):
            continue
        for p in itens:
            antes = modelo.chamadas
            estado = perguntar(agente, p["pergunta"], conversa)
            registro = {
                "id": p["id"],
                "conversa": conversa,
                "pergunta": p["pergunta"],
                "sql": estado["sql"],
                "resultado": [list(linha) for linha in estado["resultado"]] if estado["resultado"] else None,
                "recusa": estado["recusa"],
                "texto": estado["resposta"].split("\n\nConsulta usada:")[0],
                "tentativas": estado["tentativas"],
                "chamadas": modelo.chamadas - antes,
            }
            with CAMINHO_RESPOSTAS.open("a", encoding="utf-8") as arquivo:
                arquivo.write(json.dumps(registro, ensure_ascii=False) + "\n")
            print(f"{p['id']}: {registro['texto'][:90]}")

    conexao.close()
    print(f"\nPronto. Chamadas nesta rodada: {modelo.chamadas}. Agora rode: python src/v2/avaliar_agente.py")


if __name__ == "__main__":
    main()
