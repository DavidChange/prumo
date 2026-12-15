"""Roda o copiloto da v3 nas 30 perguntas do gabarito (CHAMA A API do Gemini).

Grava uma linha por pergunta em resultados/v3/respostas.jsonl. Pode ser interrompido:
ao rodar de novo, pula as perguntas já gravadas. Cada pergunta usa 2 chamadas
(1 embedding da mensagem e 1 resposta do modelo).

Uso (na raiz do projeto, com o .venv ativo e a coleção criada por indexar_politicas.py):
    caffeinate -i python src/v3/rodar_avaliacao_rag.py
"""

import json
import time

from avaliar_respostas_rag import CAMINHO_GABARITO, CAMINHO_RESPOSTAS, ler_respostas
from responder_cliente import chamar_gemini, responder

PAUSA_SEGUNDOS = 4.5  # antes de cada resposta: no máximo ~13 por minuto (o limite gratuito é 15)


def modelo_com_pausa(prompt, esquema=None):
    time.sleep(PAUSA_SEGUNDOS)
    return chamar_gemini(prompt, esquema)


def main() -> None:
    gabarito = json.loads(CAMINHO_GABARITO.read_text(encoding="utf-8"))
    CAMINHO_RESPOSTAS.parent.mkdir(parents=True, exist_ok=True)
    ja_feitas = ler_respostas() if CAMINHO_RESPOSTAS.exists() else {}

    feitas_agora = 0
    for item in gabarito:
        if item["id"] in ja_feitas:
            continue
        saida = responder(item["mensagem"], chamar_modelo=modelo_com_pausa)
        registro = {
            "id": item["id"],
            "autor": item["autor"],
            "mensagem": item["mensagem"],
            "trechos": [{"id": t["id"], "distancia": round(t["distancia"], 4)} for t in saida["trechos"]],
            "encontrou": saida["encontrou"],
            "resposta": saida["resposta"],
            "ids_citados": saida["ids_citados"],
            "valida": saida["valida"],
            "motivo": saida["motivo"],
        }
        with CAMINHO_RESPOSTAS.open("a", encoding="utf-8") as arquivo:
            arquivo.write(json.dumps(registro, ensure_ascii=False) + "\n")
        feitas_agora += 1
        print(f"{item['id']}: top-3 {[t['id'] for t in registro['trechos']]} → {registro['resposta'][:70]}")

    print(f"\nPronto. Perguntas nesta rodada: {feitas_agora} ({2 * feitas_agora} chamadas).")
    print("Agora rode: python src/v3/avaliar_respostas_rag.py")


if __name__ == "__main__":
    main()
