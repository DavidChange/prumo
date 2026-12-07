"""Gera o dataset fictício de tickets da Vereda (v0) e o oráculo de conferência."""

import csv
import random
from datetime import datetime, timedelta
from pathlib import Path

# ==============================================================================
# PASSO 1: Definir configurações fixas (semente, período, SLAs e pesos)
# ==============================================================================
SEED = 42
TOTAL_TICKETS_BASE = 180

DATA_INICIO = datetime(2026, 9, 1, 0, 0, 0)
DATA_CORTE = datetime(2026, 11, 30, 23, 59, 59)
FORMATO_DATA = "%Y-%m-%d %H:%M:%S"

SLAS_HORAS = {
    "alta": 24,
    "media": 48,
    "baixa": 72,
}

TEMAS = ["pix", "cartao", "conta", "contestacao_fraude"]
PESOS_TEMAS = [0.35, 0.30, 0.20, 0.15]

CANAIS = ["chat_app", "email", "telefone"]
PESOS_CANAIS = [0.60, 0.25, 0.15]

# Pesos de prioridade (alta, media, baixa) coerentes com cada tema
PRIORIDADES = ["alta", "media", "baixa"]
PESOS_PRIORIDADE_POR_TEMA = {
    "contestacao_fraude": [0.75, 0.20, 0.05],
    "pix": [0.45, 0.45, 0.10],
    "cartao": [0.30, 0.40, 0.30],
    "conta": [0.10, 0.40, 0.50],
}

# Chance de um ticket base ter tempo de resolução acima do SLA (20% -> faixa 15%-25%)
PROB_FORA_SLA = 0.20

COLUNAS_CSV = [
    "ticket_id",
    "cliente_id",
    "tema",
    "canal",
    "prioridade",
    "status",
    "data_abertura",
    "data_resolucao",
]

PASTA_DADOS = Path("data")
CAMINHO_CSV = PASTA_DADOS / "tickets.csv"
CAMINHO_ORACULO = PASTA_DADOS / "casos_plantados.md"


# ==============================================================================
# PASSO 2: Gerar 180 tickets base com dados aleatórios controlados
# ==============================================================================
def gerar_tickets_base(rng: random.Random) -> list[dict]:
    tickets = []
    segundos_totais = int((DATA_CORTE - DATA_INICIO).total_seconds())

    for _ in range(TOTAL_TICKETS_BASE):
        cliente_num = rng.randint(1, 120)
        cliente_id = f"CLI-{cliente_num:03d}"

        tema = rng.choices(TEMAS, weights=PESOS_TEMAS, k=1)[0]
        canal = rng.choices(CANAIS, weights=PESOS_CANAIS, k=1)[0]
        prioridade = rng.choices(
            PRIORIDADES, weights=PESOS_PRIORIDADE_POR_TEMA[tema], k=1
        )[0]

        deslocamento_segundos = rng.randint(0, segundos_totais)
        abertura = DATA_INICIO + timedelta(seconds=deslocamento_segundos)

        sla_horas = SLAS_HORAS[prioridade]
        if rng.random() < PROB_FORA_SLA:
            # Fora do SLA: entre 110% e 250% do prazo da prioridade
            horas_resolucao = rng.uniform(sla_horas * 1.10, sla_horas * 2.50)
        else:
            # Dentro do SLA: entre 1 hora e 90% do prazo da prioridade
            horas_resolucao = rng.uniform(1.0, sla_horas * 0.90)

        resolucao_prevista = abertura + timedelta(
            seconds=int(horas_resolucao * 3600)
        )

        # Se a resolução cair depois da data de corte, o ticket ainda está aberto
        if resolucao_prevista <= DATA_CORTE:
            status = "resolvido"
            data_resolucao = resolucao_prevista
        else:
            status = "aberto"
            data_resolucao = None

        tickets.append(
            {
                "cliente_id": cliente_id,
                "tema": tema,
                "canal": canal,
                "prioridade": prioridade,
                "status": status,
                "data_abertura": abertura,
                "data_resolucao": data_resolucao,
                "caso_plantado": None,
            }
        )

    return tickets


# ==============================================================================
# PASSO 3: Montar 20 tickets de casos plantados (clientes exclusivos CLI-901+)
# ==============================================================================
def criar_casos_plantados() -> list[dict]:
    casos = [
        # --- Grupo 1: Reincidência em até 30 dias (data de calendário) ---
        {
            "cliente_id": "CLI-901",
            "tema": "pix",
            "canal": "chat_app",
            "prioridade": "alta",
            "status": "resolvido",
            "data_abertura": datetime(2026, 9, 10, 10, 0, 0),
            "data_resolucao": datetime(2026, 9, 10, 18, 0, 0),
            "caso_plantado": {
                "grupo": "Reincidência em até 30 dias",
                "esperado": "CLI-901: 1º ticket em pix (base da reincidência de 5 dias); resolvido em 8h (dentro do SLA)",
            },
        },
        {
            "cliente_id": "CLI-901",
            "tema": "pix",
            "canal": "chat_app",
            "prioridade": "alta",
            "status": "resolvido",
            "data_abertura": datetime(2026, 9, 15, 14, 0, 0),
            "data_resolucao": datetime(2026, 9, 16, 2, 0, 0),
            "caso_plantado": {
                "grupo": "Reincidência em até 30 dias",
                "esperado": "CLI-901: reincidente em pix (5 dias após o anterior); resolvido em 12h (dentro do SLA)",
            },
        },
        {
            "cliente_id": "CLI-902",
            "tema": "cartao",
            "canal": "email",
            "prioridade": "media",
            "status": "resolvido",
            "data_abertura": datetime(2026, 10, 1, 9, 0, 0),
            "data_resolucao": datetime(2026, 10, 2, 9, 0, 0),
            "caso_plantado": {
                "grupo": "Reincidência em até 30 dias",
                "esperado": "CLI-902: 1º ticket em cartao (base da reincidência de 15 dias); resolvido em 24h (dentro do SLA)",
            },
        },
        {
            "cliente_id": "CLI-902",
            "tema": "cartao",
            "canal": "telefone",
            "prioridade": "media",
            "status": "resolvido",
            "data_abertura": datetime(2026, 10, 16, 11, 0, 0),
            "data_resolucao": datetime(2026, 10, 17, 5, 0, 0),
            "caso_plantado": {
                "grupo": "Reincidência em até 30 dias",
                "esperado": "CLI-902: reincidente em cartao (15 dias após o anterior); resolvido em 18h (dentro do SLA)",
            },
        },
        {
            "cliente_id": "CLI-903",
            "tema": "conta",
            "canal": "email",
            "prioridade": "baixa",
            "status": "resolvido",
            "data_abertura": datetime(2026, 9, 20, 8, 0, 0),
            "data_resolucao": datetime(2026, 9, 21, 8, 0, 0),
            "caso_plantado": {
                "grupo": "Reincidência em até 30 dias",
                "esperado": "CLI-903: 1º ticket em conta (base da borda exata de 30 dias); resolvido em 24h (dentro do SLA)",
            },
        },
        {
            "cliente_id": "CLI-903",
            "tema": "conta",
            "canal": "chat_app",
            "prioridade": "baixa",
            "status": "resolvido",
            "data_abertura": datetime(2026, 10, 20, 20, 0, 0),
            "data_resolucao": datetime(2026, 10, 21, 20, 0, 0),
            "caso_plantado": {
                "grupo": "Reincidência em até 30 dias",
                "esperado": "CLI-903: reincidente em conta — borda de 30 dias por calendário (20/09 -> 20/10, ignorando a hora); resolvido em 24h (dentro do SLA)",
            },
        },
        # --- Grupo 2: Repetição acima de 30 dias (NÃO reincidente) ---
        {
            "cliente_id": "CLI-904",
            "tema": "pix",
            "canal": "chat_app",
            "prioridade": "alta",
            "status": "resolvido",
            "data_abertura": datetime(2026, 9, 5, 22, 0, 0),
            "data_resolucao": datetime(2026, 9, 6, 6, 0, 0),
            "caso_plantado": {
                "grupo": "Repetição acima de 30 dias",
                "esperado": "CLI-904: 1º ticket em pix (base da borda de 31 dias); resolvido em 8h (dentro do SLA)",
            },
        },
        {
            "cliente_id": "CLI-904",
            "tema": "pix",
            "canal": "chat_app",
            "prioridade": "alta",
            "status": "resolvido",
            "data_abertura": datetime(2026, 10, 6, 6, 0, 0),
            "data_resolucao": datetime(2026, 10, 6, 14, 0, 0),
            "caso_plantado": {
                "grupo": "Repetição acima de 30 dias",
                "esperado": "CLI-904: NÃO reincidente em pix — borda de 31 dias por calendário (05/09 -> 06/10, ignorando a hora); resolvido em 8h (dentro do SLA)",
            },
        },
        {
            "cliente_id": "CLI-905",
            "tema": "contestacao_fraude",
            "canal": "telefone",
            "prioridade": "alta",
            "status": "resolvido",
            "data_abertura": datetime(2026, 9, 8, 11, 0, 0),
            "data_resolucao": datetime(2026, 9, 8, 21, 0, 0),
            "caso_plantado": {
                "grupo": "Repetição acima de 30 dias",
                "esperado": "CLI-905: 1º ticket em contestacao_fraude (base da repetição de 45 dias); resolvido em 10h (dentro do SLA)",
            },
        },
        {
            "cliente_id": "CLI-905",
            "tema": "contestacao_fraude",
            "canal": "telefone",
            "prioridade": "alta",
            "status": "resolvido",
            "data_abertura": datetime(2026, 10, 23, 15, 0, 0),
            "data_resolucao": datetime(2026, 10, 24, 3, 0, 0),
            "caso_plantado": {
                "grupo": "Repetição acima de 30 dias",
                "esperado": "CLI-905: NÃO reincidente em contestacao_fraude (45 dias após o anterior); resolvido em 12h (dentro do SLA)",
            },
        },
        # --- Grupo 3: Outliers de tempo de resolução ---
        {
            "cliente_id": "CLI-906",
            "tema": "contestacao_fraude",
            "canal": "telefone",
            "prioridade": "alta",
            "status": "resolvido",
            "data_abertura": datetime(2026, 9, 12, 10, 0, 0),
            "data_resolucao": datetime(2026, 9, 27, 10, 0, 0),
            "caso_plantado": {
                "grupo": "Outliers de tempo de resolução",
                "esperado": "outlier resolvido em 360h (15 dias); entra na pergunta 4 puxando a média acima da mediana; fora do SLA (> 24h) na pergunta 5",
            },
        },
        {
            "cliente_id": "CLI-907",
            "tema": "cartao",
            "canal": "email",
            "prioridade": "media",
            "status": "resolvido",
            "data_abertura": datetime(2026, 10, 3, 14, 0, 0),
            "data_resolucao": datetime(2026, 10, 23, 14, 0, 0),
            "caso_plantado": {
                "grupo": "Outliers de tempo de resolução",
                "esperado": "outlier resolvido em 480h (20 dias); entra na pergunta 4 puxando a média acima da mediana; fora do SLA (> 48h) na pergunta 5",
            },
        },
        {
            "cliente_id": "CLI-908",
            "tema": "pix",
            "canal": "chat_app",
            "prioridade": "alta",
            "status": "resolvido",
            "data_abertura": datetime(2026, 10, 10, 9, 0, 0),
            "data_resolucao": datetime(2026, 10, 20, 9, 0, 0),
            "caso_plantado": {
                "grupo": "Outliers de tempo de resolução",
                "esperado": "outlier resolvido em 240h (10 dias); entra na pergunta 4 puxando a média acima da mediana; fora do SLA (> 24h) na pergunta 5",
            },
        },
        # --- Grupo 4: Abertos dentro do SLA na data de corte ---
        {
            "cliente_id": "CLI-909",
            "tema": "pix",
            "canal": "chat_app",
            "prioridade": "alta",
            "status": "aberto",
            "data_abertura": datetime(2026, 11, 30, 14, 0, 0),
            "data_resolucao": None,
            "caso_plantado": {
                "grupo": "Abertos dentro do SLA",
                "esperado": "aberto (alta) na pergunta 3; fora da conta na pergunta 4; fora da conta na pergunta 5 (apenas ~10h até o corte, SLA 24h)",
            },
        },
        {
            "cliente_id": "CLI-910",
            "tema": "cartao",
            "canal": "email",
            "prioridade": "media",
            "status": "aberto",
            "data_abertura": datetime(2026, 11, 29, 12, 0, 0),
            "data_resolucao": None,
            "caso_plantado": {
                "grupo": "Abertos dentro do SLA",
                "esperado": "aberto (media) na pergunta 3; fora da conta na pergunta 4; fora da conta na pergunta 5 (~36h até o corte, SLA 48h)",
            },
        },
        {
            "cliente_id": "CLI-911",
            "tema": "conta",
            "canal": "chat_app",
            "prioridade": "baixa",
            "status": "aberto",
            "data_abertura": datetime(2026, 11, 28, 18, 0, 0),
            "data_resolucao": None,
            "caso_plantado": {
                "grupo": "Abertos dentro do SLA",
                "esperado": "aberto (baixa) na pergunta 3; fora da conta na pergunta 4; fora da conta na pergunta 5 (~54h até o corte, SLA 72h)",
            },
        },
        # --- Grupo 5: Abertos fora do SLA na data de corte ---
        {
            "cliente_id": "CLI-912",
            "tema": "contestacao_fraude",
            "canal": "telefone",
            "prioridade": "alta",
            "status": "aberto",
            "data_abertura": datetime(2026, 11, 28, 10, 0, 0),
            "data_resolucao": None,
            "caso_plantado": {
                "grupo": "Abertos fora do SLA",
                "esperado": "aberto (alta) na pergunta 3; fora da conta na pergunta 4; fora do SLA na pergunta 5 (~62h até o corte, SLA 24h)",
            },
        },
        {
            "cliente_id": "CLI-913",
            "tema": "pix",
            "canal": "chat_app",
            "prioridade": "alta",
            "status": "aberto",
            "data_abertura": datetime(2026, 11, 27, 15, 0, 0),
            "data_resolucao": None,
            "caso_plantado": {
                "grupo": "Abertos fora do SLA",
                "esperado": "aberto (alta) na pergunta 3; fora da conta na pergunta 4; fora do SLA na pergunta 5 (~81h até o corte, SLA 24h)",
            },
        },
        {
            "cliente_id": "CLI-914",
            "tema": "cartao",
            "canal": "email",
            "prioridade": "media",
            "status": "aberto",
            "data_abertura": datetime(2026, 11, 26, 10, 0, 0),
            "data_resolucao": None,
            "caso_plantado": {
                "grupo": "Abertos fora do SLA",
                "esperado": "aberto (media) na pergunta 3; fora da conta na pergunta 4; fora do SLA na pergunta 5 (~110h até o corte, SLA 48h)",
            },
        },
        {
            "cliente_id": "CLI-915",
            "tema": "conta",
            "canal": "telefone",
            "prioridade": "baixa",
            "status": "aberto",
            "data_abertura": datetime(2026, 11, 25, 9, 0, 0),
            "data_resolucao": None,
            "caso_plantado": {
                "grupo": "Abertos fora do SLA",
                "esperado": "aberto (baixa) na pergunta 3; fora da conta na pergunta 4; fora do SLA na pergunta 5 (~135h até o corte, SLA 72h)",
            },
        },
    ]
    return casos


# ==============================================================================
# PASSO 4: Juntar os 200 tickets, ordenar por data_abertura e formatar datas
# ==============================================================================
def montar_dataset(tickets_base: list[dict], casos_plantados: list[dict]) -> list[dict]:
    todos = tickets_base + casos_plantados
    todos.sort(key=lambda t: t["data_abertura"])

    for indice, ticket in enumerate(todos, start=1):
        ticket["ticket_id"] = f"TKT-{indice:04d}"
        ticket["data_abertura_str"] = ticket["data_abertura"].strftime(FORMATO_DATA)
        if ticket["data_resolucao"] is not None:
            ticket["data_resolucao_str"] = ticket["data_resolucao"].strftime(FORMATO_DATA)
        else:
            ticket["data_resolucao_str"] = ""

    return todos


# ==============================================================================
# PASSO 5: Validar coerência de todos os tickets (parar com erro se falhar)
# ==============================================================================
def validar_coerencia(tickets: list[dict]) -> None:
    for ticket in tickets:
        tid = ticket["ticket_id"]
        abertura = ticket["data_abertura"]
        resolucao = ticket["data_resolucao"]
        status = ticket["status"]

        if abertura > DATA_CORTE:
            raise ValueError(f"{tid}: data_abertura depois da data de corte.")

        if status == "aberto" and resolucao is not None:
            raise ValueError(f"{tid}: ticket aberto não pode ter data_resolucao.")

        if status == "resolvido" and resolucao is None:
            raise ValueError(f"{tid}: ticket resolvido precisa ter data_resolucao.")

        if resolucao is not None:
            if resolucao < abertura:
                raise ValueError(f"{tid}: data_resolucao antes de data_abertura.")
            if resolucao > DATA_CORTE:
                raise ValueError(f"{tid}: data_resolucao depois da data de corte.")


# ==============================================================================
# PASSO 6: Salvar data/tickets.csv
# ==============================================================================
def salvar_csv(tickets: list[dict], caminho: Path) -> None:
    caminho.parent.mkdir(parents=True, exist_ok=True)
    with caminho.open("w", newline="", encoding="utf-8") as arquivo:
        escritor = csv.DictWriter(arquivo, fieldnames=COLUNAS_CSV)
        escritor.writeheader()
        for ticket in tickets:
            escritor.writerow(
                {
                    "ticket_id": ticket["ticket_id"],
                    "cliente_id": ticket["cliente_id"],
                    "tema": ticket["tema"],
                    "canal": ticket["canal"],
                    "prioridade": ticket["prioridade"],
                    "status": ticket["status"],
                    "data_abertura": ticket["data_abertura_str"],
                    "data_resolucao": ticket["data_resolucao_str"],
                }
            )


# ==============================================================================
# PASSO 7: Gerar o oráculo data/casos_plantados.md (resultado por caso individual)
# ==============================================================================
def salvar_oraculo(tickets: list[dict], caminho: Path) -> None:
    grupos_ordem = [
        "Reincidência em até 30 dias",
        "Repetição acima de 30 dias",
        "Outliers de tempo de resolução",
        "Abertos dentro do SLA",
        "Abertos fora do SLA",
    ]

    por_grupo: dict[str, list[dict]] = {g: [] for g in grupos_ordem}
    for ticket in tickets:
        info = ticket["caso_plantado"]
        if info is not None:
            por_grupo[info["grupo"]].append(ticket)

    linhas = [
        "# Casos plantados — Oráculo da v0 (Vereda)",
        "",
        f"Data de corte fixa: `{DATA_CORTE.strftime(FORMATO_DATA)}`",
        "",
        "Cada item abaixo é um caso criado de propósito em `data/tickets.csv` (clientes exclusivos `CLI-901` a `CLI-915`) e o resultado esperado para ele individualmente nas consultas da v0.",
        "",
    ]

    for grupo in grupos_ordem:
        linhas.append(f"## {grupo}")
        for ticket in por_grupo[grupo]:
            resolucao_txt = ticket["data_resolucao_str"] or "(aberto)"
            esperado = ticket["caso_plantado"]["esperado"]
            linhas.append(
                f"- **{ticket['ticket_id']}** (`{ticket['cliente_id']}`, tema `{ticket['tema']}`, prioridade `{ticket['prioridade']}`, abertura `{ticket['data_abertura_str']}`, resolução `{resolucao_txt}`): {esperado}."
            )
        linhas.append("")

    caminho.parent.mkdir(parents=True, exist_ok=True)
    caminho.write_text("\n".join(linhas), encoding="utf-8")


def main() -> None:
    rng = random.Random(SEED)
    tickets_base = gerar_tickets_base(rng)
    casos_plantados = criar_casos_plantados()
    todos = montar_dataset(tickets_base, casos_plantados)
    validar_coerencia(todos)
    salvar_csv(todos, CAMINHO_CSV)
    salvar_oraculo(todos, CAMINHO_ORACULO)
    print(f"Gerados {len(todos)} tickets em {CAMINHO_CSV} e oráculo em {CAMINHO_ORACULO}.")


if __name__ == "__main__":
    main()
