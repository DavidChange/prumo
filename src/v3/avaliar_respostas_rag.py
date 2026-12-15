"""Dá a nota do copiloto da v3 nas 30 perguntas do gabarito (não chama a API).

Lê resultados/v3/respostas.jsonl (gravado por rodar_avaliacao_rag.py), compara com
data/v3/gabarito_v3.json e mostra as medidas separadas por autor (David e Claude).
Grava o relatório também em resultados/v3/relatorio_automatico.md.

Uso (na raiz do projeto, com o .venv ativo):
    python src/v3/avaliar_respostas_rag.py
"""

import json
import re
from pathlib import Path

RAIZ_PROJETO = Path(__file__).resolve().parent.parent.parent
CAMINHO_GABARITO = RAIZ_PROJETO / "data" / "v3" / "gabarito_v3.json"
CAMINHO_RESPOSTAS = RAIZ_PROJETO / "resultados" / "v3" / "respostas.jsonl"
CAMINHO_RELATORIO = RAIZ_PROJETO / "resultados" / "v3" / "relatorio_automatico.md"

NUMERO = re.compile(r"\d+(?:[.,]\d+)?")


# ==============================================================================
# PASSO 1: Números do fato-chave (a única parte do fato que o código confere)
# ==============================================================================
def numeros_do_fato(fatos: list[str]) -> list[str]:
    """Todos os números escritos nos fatos-chave: "R$ 6,50" → "6,50"; "90 dias" → "90"."""
    return [n for fato in fatos for n in NUMERO.findall(fato)]


def numero_na_resposta(numero: str, texto: str) -> bool:
    """O número aparece no texto como número inteiro (2 não casa com 20 nem com 2,5).

    Aceita vírgula ou ponto ("6,50" ou "6.50") e, quando os centavos são ",00",
    aceita também sem centavos ("R$ 200" vale para "200,00").
    """
    parte_inteira, _, centavos = numero.replace(".", ",").partition(",")
    formas = [parte_inteira + r"[.,]" + centavos] if centavos else [parte_inteira]
    if centavos == "00":
        formas.append(parte_inteira)
    for forma in formas:
        if re.search(rf"(?<![\d.,]){forma}(?![\d]|[.,]\d)", texto):
            return True
    return False


# ==============================================================================
# PASSO 2: Avaliar uma pergunta
# ==============================================================================
def avaliar_pergunta(item: dict, registro: dict) -> dict:
    """Compara a resposta gravada com o gabarito. None = medida não se aplica."""
    esperados = item["ids_esperados"]
    top3 = [t["id"] for t in registro["trechos"]]
    citados = registro["ids_citados"]
    avaliacao = {
        "id": item["id"],
        "autor": item["autor"],
        "cobertura": bool(esperados),
        "top3": top3,
        "citados": citados,
        "valida": registro["valida"],
        "busca_top3": None,
        "busca_top1": None,
        "citacao_certa": None,
        "numeros_ok": None,
        "nao_encontrei_ok": None,
    }
    if esperados:
        avaliacao["busca_top3"] = all(i in top3 for i in esperados)
        avaliacao["busca_top1"] = bool(top3) and top3[0] in esperados
        avaliacao["citacao_certa"] = (
            registro["valida"] and registro["encontrou"] and set(esperados) <= set(citados)
        )
        numeros = numeros_do_fato(item["fato_chave"])
        if numeros:  # fato sem número fica para a leitura do David
            avaliacao["numeros_ok"] = all(numero_na_resposta(n, registro["resposta"]) for n in numeros)
    else:
        avaliacao["nao_encontrei_ok"] = registro["valida"] and not registro["encontrou"]
    return avaliacao


# ==============================================================================
# PASSO 3: Resumo por autor
# ==============================================================================
MEDIDAS = [
    ("busca_top3", "Busca: IDs esperados no top-3"),
    ("busca_top1", "Busca: esperado em 1º lugar"),
    ("citacao_certa", "Citação válida com os IDs esperados"),
    ("numeros_ok", "Números do fato-chave na resposta"),
    ("nao_encontrei_ok", "Sem cobertura: \"não encontrei\" válido"),
]


def resumir(avaliacoes: list[dict], autor: str) -> dict:
    """Para cada medida: (acertos, total). O total conta só as perguntas em que ela se aplica."""
    do_autor = [a for a in avaliacoes if a["autor"] == autor]
    resumo = {}
    for chave, _ in MEDIDAS:
        aplicaveis = [a[chave] for a in do_autor if a[chave] is not None]
        resumo[chave] = (sum(aplicaveis), len(aplicaveis))
    return resumo


# ==============================================================================
# PASSO 4: Relatório
# ==============================================================================
def ler_respostas(caminho: Path = CAMINHO_RESPOSTAS) -> dict:
    registros = {}
    for linha in caminho.read_text(encoding="utf-8").splitlines():
        if linha.strip():
            registro = json.loads(linha)
            registros[registro["id"]] = registro
    return registros


def montar_relatorio(avaliacoes: list[dict], registros: dict) -> str:
    linhas = ["# v3: relatório automático da avaliação", ""]
    linhas.append("| Medida | David (24) | Claude, pegadinhas (6) |")
    linhas.append("|---|---|---|")
    resumos = {autor: resumir(avaliacoes, autor) for autor in ("David", "Claude")}
    for chave, nome in MEDIDAS:
        celulas = []
        for autor in ("David", "Claude"):
            acertos, total = resumos[autor][chave]
            celulas.append(f"{acertos} de {total}" if total else "—")
        linhas.append(f"| {nome} | {celulas[0]} | {celulas[1]} |")

    linhas += ["", "## Para a leitura do David", ""]
    for a in avaliacoes:
        r = registros[a["id"]]
        problemas = [chave for chave, _ in MEDIDAS if a[chave] is False]
        sem_numero = a["cobertura"] and a["numeros_ok"] is None
        marca = "DIVERGÊNCIA: " + ", ".join(problemas) if problemas else (
            "fato sem número: conferir lendo" if sem_numero else "ok na conferência automática")
        linhas.append(f"### {a['id']} ({a['autor']}): {marca}")
        linhas.append(f"- Mensagem: {r['mensagem']}")
        linhas.append(f"- Top-3: {', '.join(a['top3'])}  |  citados: {', '.join(a['citados']) or 'nenhum'}"
                      f"  |  válida: {'sim' if a['valida'] else 'não (' + str(r['motivo']) + ')'}")
        linhas.append(f"- Resposta: {r['resposta']}")
        linhas.append("")
    return "\n".join(linhas)


def main() -> None:
    gabarito = json.loads(CAMINHO_GABARITO.read_text(encoding="utf-8"))
    registros = ler_respostas()
    faltando = [item["id"] for item in gabarito if item["id"] not in registros]
    if faltando:
        raise SystemExit(f"Faltam respostas para: {', '.join(faltando)}. Rode rodar_avaliacao_rag.py.")
    avaliacoes = [avaliar_pergunta(item, registros[item["id"]]) for item in gabarito]
    relatorio = montar_relatorio(avaliacoes, registros)
    CAMINHO_RELATORIO.write_text(relatorio + "\n", encoding="utf-8")
    print(relatorio.split("## Para a leitura do David")[0])
    print(f"Relatório completo (com as respostas para ler): {CAMINHO_RELATORIO.relative_to(RAIZ_PROJETO)}")


if __name__ == "__main__":
    main()
