"""Dá a nota do agente da v2 nas 30 perguntas (não chama a API).

Lê resultados/v2/respostas.jsonl (gravado por rodar_avaliacao.py), compara com
data/v2/perguntas.json e mostra o acerto geral, por tipo, os erros e o uso do loop.
Uso (na raiz do projeto, com o .venv ativo):
    python src/v2/avaliar_agente.py
"""

import json
import re
from collections import defaultdict
from pathlib import Path

RAIZ_PROJETO = Path(__file__).resolve().parent.parent.parent
CAMINHO_PERGUNTAS = RAIZ_PROJETO / "data" / "v2" / "perguntas.json"
CAMINHO_RESPOSTAS = RAIZ_PROJETO / "resultados" / "v2" / "respostas.jsonl"

TOLERANCIA = 0.05  # 39.62 conta como 39.6; 39.7 não


# ==============================================================================
# PASSO 1: Comparar valores e decidir acerto (o que o pytest testa)
# ==============================================================================
def valores_iguais(obtido, esperado) -> bool:
    """Números com tolerância; textos sem diferença de maiúsculas e espaços."""
    numeros = (int, float)
    if isinstance(esperado, numeros) and isinstance(obtido, numeros) and not isinstance(obtido, bool):
        return abs(obtido - esperado) <= TOLERANCIA
    if isinstance(esperado, str) and isinstance(obtido, str):
        return obtido.strip().lower() == esperado.strip().lower()
    return False


def acertou(tipo: str, esperado, resultado) -> bool:
    """resultado = linhas devolvidas pela consulta do agente (None se nenhuma consulta rodou)."""
    if tipo == "recusa":
        # Acerto = nenhuma consulta executada (o agente recusou ou desistiu).
        return resultado is None
    if not resultado:
        return False
    if isinstance(esperado, dict):
        # Lista por grupo (ex.: tickets por tema): cada par precisa aparecer numa linha.
        return all(
            any(any(valores_iguais(v, chave) for v in linha) and any(valores_iguais(v, valor) for v in linha)
                for linha in resultado)
            for chave, valor in esperado.items()
        )
    # Um valor só: precisa estar na PRIMEIRA linha (em "qual tema tem mais", a ordem importa).
    return any(valores_iguais(v, esperado) for v in resultado[0])


def numero_no_texto(esperado, texto: str):
    """Conferência extra: o número esperado aparece na frase? Aceita 39,6 e 39.6.
    Não confunde 2 com 20 nem com 2,5. Devolve None quando o esperado não é número."""
    if isinstance(esperado, bool) or not isinstance(esperado, (int, float)) or not texto:
        return None
    if isinstance(esperado, float) and not esperado.is_integer():
        numero = f"{esperado:.1f}".replace(".", "[.,]")
    else:
        numero = str(int(esperado))
    # Antes: não pode ter dígito nem "dígito + separador". Depois: nem dígito, nem separador + dígito.
    padrao = rf"(?<![\d])(?<![\d][.,]){numero}(?![\d])(?![.,]\d)"
    return re.search(padrao, texto) is not None


# ==============================================================================
# PASSO 2: Ler os arquivos
# ==============================================================================
def ler_respostas(caminho: Path) -> dict:
    """Uma linha JSON por pergunta. Se uma pergunta aparece duas vezes (rodada retomada), vale a última."""
    respostas = {}
    for linha in caminho.read_text(encoding="utf-8").splitlines():
        if linha.strip():
            registro = json.loads(linha)
            respostas[registro["id"]] = registro
    return respostas


# ==============================================================================
# PASSO 3: Relatório
# ==============================================================================
def main() -> None:
    perguntas = json.loads(CAMINHO_PERGUNTAS.read_text(encoding="utf-8"))
    respostas = ler_respostas(CAMINHO_RESPOSTAS)

    faltando = [p["id"] for p in perguntas if p["id"] not in respostas]
    if faltando:
        print(f"Atenção: {len(faltando)} perguntas sem resposta: {faltando}. Elas contam como erro.\n")

    por_tipo = defaultdict(lambda: [0, 0])
    erros, texto_divergente = [], []
    usaram_loop = salvas_pelo_loop = chamadas = 0

    for p in perguntas:
        r = respostas.get(p["id"], {})
        ok = acertou(p["tipo"], p["resposta_esperada"], r.get("resultado")) if r else False
        por_tipo[p["tipo"]][0] += ok
        por_tipo[p["tipo"]][1] += 1
        chamadas += r.get("chamadas", 0)
        if r.get("tentativas", 0) > 0:
            usaram_loop += 1
            salvas_pelo_loop += ok
        if not ok:
            erros.append((p, r))
        elif numero_no_texto(p["resposta_esperada"], r.get("texto", "")) is False:
            texto_divergente.append((p, r))

    total_ok = sum(v[0] for v in por_tipo.values())
    print(f"ACERTO GERAL: {total_ok} de {len(perguntas)} ({100 * total_ok / len(perguntas):.0f}%)\n")
    print("Por tipo:")
    for tipo, (ok, n) in por_tipo.items():
        print(f"  {tipo:<17} {ok:>2} de {n:<2} ({100 * ok / n:.0f}%)")

    print(f"\nLoop de revisão: {usaram_loop} perguntas precisaram corrigir; {salvas_pelo_loop} terminaram certas.")
    print(f"Chamadas à API: {chamadas} ({chamadas / len(perguntas):.1f} por pergunta)")

    print(f"\nERROS ({len(erros)}):")
    for p, r in erros:
        print(f"- {p['id']} | {p['pergunta']}\n    esperado: {p['resposta_esperada']}"
              f" | obtido: {(r.get('resultado') or [None])[:3]} | recusa: {r.get('recusa')}"
              f"\n    consulta: {r.get('sql')}")

    print(f"\nCONSULTA CERTA, FRASE SEM O NÚMERO ESPERADO ({len(texto_divergente)}) — conferir à mão:")
    for p, r in texto_divergente:
        print(f"- {p['id']} | esperado {p['resposta_esperada']} | frase: {r.get('texto')}")


if __name__ == "__main__":
    main()
