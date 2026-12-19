"""Mede a máscara nas 10 mensagens novas (Decisão 5), sem API.

Em data/v5/mensagens_mascara.json, "esperado" é o texto inteiro depois da máscara. Quando é null,
a mensagem não tem dado pessoal e precisa sair idêntica. O relatório traz o SHA-256 de mascara.py,
para mostrar qual versão do código foi medida.

Uso (na raiz do projeto):
    python src/v5/medir_mascara.py
"""

import hashlib
import json
import sys
from pathlib import Path

from mascara import mascarar

RAIZ_PROJETO = Path(__file__).resolve().parent.parent.parent
CAMINHO_MENSAGENS = RAIZ_PROJETO / "data" / "v5" / "mensagens_mascara.json"
CAMINHO_RELATORIO = RAIZ_PROJETO / "resultados" / "v5" / "mascara.md"


def medir(mensagens: list[dict]) -> list[dict]:
    """Compara o texto inteiro: mascarar a mais também é erro."""
    resultados = []
    for item in mensagens:
        saida = mascarar(item["mensagem"])
        esperado = item["mensagem"] if item["esperado"] is None else item["esperado"]
        resultados.append({"id": item["id"], "com_dado": item["esperado"] is not None,
                           "saida": saida, "certo": saida == esperado})
    return resultados


def montar_relatorio(resultados: list[dict], versao: str) -> str:
    def placar(grupo: list[dict]) -> str:
        return f"{sum(r['certo'] for r in grupo)} de {len(grupo)}"

    linhas = ["# v5 — Máscara nas 10 mensagens novas", "", "Gerado por `src/v5/medir_mascara.py`, sem API.", "",
              f"- Com dado pessoal, que deve sumir: **{placar([r for r in resultados if r['com_dado']])}**",
              f"- Só com números do caso, que devem ficar: **{placar([r for r in resultados if not r['com_dado']])}**",
              f"- SHA-256 de `src/v5/mascara.py`: `{versao}`", "",
              "| Mensagem | Resultado | Texto que sai da máscara |", "|---|---|---|"]
    linhas += [f"| {r['id']} | {'certo' if r['certo'] else '**ERRADO**'} | {r['saida']} |" for r in resultados]
    return "\n".join(linhas) + "\n"


if __name__ == "__main__":
    resultados = medir(json.loads(CAMINHO_MENSAGENS.read_text(encoding="utf-8")))
    versao = hashlib.sha256((Path(__file__).parent / "mascara.py").read_bytes()).hexdigest()
    relatorio = montar_relatorio(resultados, versao)
    CAMINHO_RELATORIO.write_text(relatorio, encoding="utf-8")
    print(relatorio)
    sys.exit(0 if all(r["certo"] for r in resultados) else 1)
