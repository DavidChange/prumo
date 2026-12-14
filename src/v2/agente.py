"""Agente da v2: responde em português perguntas do gestor consultando o banco da v0.

Grafo em LangGraph:
    gerar_sql → conferir → executar → responder
    (erro em qualquer etapa volta para gerar_sql, até 3 tentativas; na 3ª falha, desistir)
    (pergunta que o banco não responde: gerar_sql → recusar)

Uso (na raiz do projeto, com o .venv ativo):
    python src/v2/agente.py
"""

import json
import operator
import os
import sqlite3
import uuid
from pathlib import Path
from typing import Annotated, Callable, Optional, TypedDict

from dotenv import load_dotenv
from google import genai
from langgraph.checkpoint.memory import InMemorySaver
from langgraph.graph import END, START, StateGraph

from guardrail import ConsultaRecusada, abrir_conexao_leitura, conferir_consulta

# ==============================================================================
# PASSO 1: Caminhos, chave de API, modelo e limites
# ==============================================================================
RAIZ_PROJETO = Path(__file__).resolve().parent.parent.parent
CAMINHO_BANCO = RAIZ_PROJETO / "data" / "prumo.db"
load_dotenv(RAIZ_PROJETO / ".env")  # coloca GEMINI_API_KEY no ambiente; a chave nunca fica no código

MODELO = "gemini-3.1-flash-lite"
MAX_TENTATIVAS = 3       # loop de revisão: depois da 3ª falha, o agente desiste
MAX_LINHAS_NO_PROMPT = 20  # quantas linhas do resultado o modelo vê para escrever a resposta
MAX_TURNOS_HISTORICO = 5   # quantas perguntas anteriores da conversa entram no prompt

# ==============================================================================
# PASSO 2: O que o modelo precisa saber (tabelas e regras de negócio da v0)
# ==============================================================================
CONTEXTO_BANCO = """Banco SQLite da Vereda (fintech fictícia de conta digital, Pix e cartão).

Tabela tickets (um chamado por linha):
- ticket_id TEXT (ex.: TKT-0001)
- cliente_id TEXT (ex.: CLI-021)
- tema TEXT: 'pix', 'cartao', 'conta' ou 'contestacao_fraude'
- canal TEXT: 'chat_app', 'email' ou 'telefone'
- prioridade TEXT: 'alta', 'media' ou 'baixa'
- status TEXT: 'aberto' ou 'resolvido'
- data_abertura TEXT no formato 'AAAA-MM-DD HH:MM:SS'
- data_resolucao TEXT no mesmo formato; vazia (NULL) quando o status é 'aberto'

Tabela parametros: uma linha com nome = 'data_corte' e valor = '2026-11-30 23:59:59'.

Regras:
- "Hoje" é a data de corte, 2026-11-30 (segunda-feira). Os dados vão de 2026-09-01 a 2026-11-30.
- "Esta semana" é a semana de segunda a domingo que contém a data de corte: 2026-11-30 a 2026-12-06.
  "Semana passada" é 2026-11-23 a 2026-11-29. "Este mês" é novembro de 2026.
  "Últimos 7 dias" são as datas de 2026-11-24 a 2026-11-30.
- Tempos são em horas corridas: (julianday(fim) - julianday(inicio)) * 24.
- SLA por prioridade: alta 24 horas, media 48, baixa 72. Um ticket está fora do SLA se foi
  resolvido depois do prazo, ou se ainda está aberto e o prazo venceu antes da data de corte.
  Tickets abertos ainda dentro do prazo ficam fora da conta (nem no total, nem nos fora do SLA).
- Reincidência: o mesmo cliente abre outro ticket no mesmo tema de 0 a 30 dias de calendário depois
  do anterior (use date() para ignorar a hora). A taxa de reincidência de um tema conta clientes:
  clientes que reincidiram pelo menos uma vez / clientes com ticket naquele tema, em %.
- Mediana não é calculada por este agente.
"""

PROMPT_GERAR = """Você escreve consultas SQL (SQLite) para responder perguntas da gestão de atendimento.

{contexto}
Conversa até aqui (perguntas anteriores, da mais antiga para a mais recente):
{historico}

Pergunta atual: {pergunta}
{erro_anterior}
Devolva um JSON com UM dos dois campos:
- "sql": uma única consulta SELECT (ou WITH ... SELECT) que responde à pergunta atual. Se a pergunta
  for uma continuação ("e só os de...", "e em setembro?"), use a conversa para completar o que falta.
- "recusa": um motivo curto, em português, quando a pergunta pede para alterar dados, pede uma
  mediana, ou pede algo que as tabelas não têm (por exemplo, o texto do chamado ou nota de satisfação).
"""

PROMPT_RESPONDER = """Você responde à gestão de atendimento da Vereda, em português, em uma ou duas frases.

Pergunta: {pergunta}
Consulta usada: {sql}
Resultado (colunas {colunas}): {linhas}

Regras:
- Use só os números do resultado; não invente nem recalcule.
- Se a pergunta envolve um período ("esta semana", "este mês", "últimos 7 dias"), diga as datas usadas.
- Se o resultado for uma média de tempo, avise que a média é puxada por casos extremos.
"""

ESQUEMA_GERAR = {
    "type": "OBJECT",
    "properties": {"sql": {"type": "STRING"}, "recusa": {"type": "STRING"}},
}


# ==============================================================================
# PASSO 3: Chamar o modelo (a única função que conhece o provedor)
# ==============================================================================
def chamar_gemini(prompt: str, esquema: Optional[dict] = None) -> str:
    """Envia um prompt ao Gemini e devolve o texto. Com esquema, pede a resposta em JSON."""
    cliente = genai.Client(api_key=os.environ["GEMINI_API_KEY"])
    config = {"temperature": 0}
    if esquema:
        config.update({"response_mime_type": "application/json", "response_schema": esquema})
    resposta = cliente.models.generate_content(model=MODELO, contents=prompt, config=config)
    return resposta.text


# ==============================================================================
# PASSO 4: O estado (o dicionário que passa de nó em nó)
# ==============================================================================
class Estado(TypedDict):
    pergunta: str
    sql: Optional[str]            # consulta escrita pelo modelo
    sql_pronta: Optional[str]     # consulta aprovada pelo guardrail (com LIMIT 100)
    colunas: Optional[list]
    resultado: Optional[list]     # linhas devolvidas pelo banco
    erro: Optional[str]           # motivo da última falha (volta para o modelo)
    tentativas: int
    recusa: Optional[str]
    resposta: Optional[str]
    # operator.add: cada turno ACRESCENTA ao histórico em vez de substituí-lo.
    # O checkpointer guarda o histórico entre as perguntas da mesma conversa (memória).
    historico: Annotated[list, operator.add]


def texto_do_historico(historico: list) -> str:
    if not historico:
        return "(nenhuma)"
    linhas = []
    for turno in historico[-MAX_TURNOS_HISTORICO:]:
        linhas.append(f"- Pergunta: {turno['pergunta']}\n  SQL: {turno['sql']}\n  Resposta: {turno['resposta']}")
    return "\n".join(linhas)


# ==============================================================================
# PASSO 5: Montar o grafo
# ==============================================================================
def construir_agente(conexao: sqlite3.Connection, chamar_modelo: Callable = chamar_gemini):
    """Devolve o agente compilado. chamar_modelo entra como parâmetro para os testes
    usarem um modelo de mentira, sem gastar API."""

    def falhou(estado: Estado, motivo: str) -> dict:
        return {"erro": motivo, "tentativas": estado["tentativas"] + 1}

    # --- Nós: cada um recebe o estado e devolve só o que muda ---
    def gerar_sql(estado: Estado) -> dict:
        erro_anterior = ""
        if estado["erro"]:
            erro_anterior = (
                f"\nA tentativa anterior falhou.\nConsulta anterior: {estado['sql']}\n"
                f"Problema: {estado['erro']}\nCorrija a consulta.\n"
            )
        prompt = PROMPT_GERAR.format(
            contexto=CONTEXTO_BANCO,
            historico=texto_do_historico(estado["historico"]),
            pergunta=estado["pergunta"],
            erro_anterior=erro_anterior,
        )
        texto = chamar_modelo(prompt, ESQUEMA_GERAR)
        try:
            dados = json.loads(texto)
        except (json.JSONDecodeError, TypeError):
            return falhou(estado, "A resposta não veio em JSON. Devolva só o JSON pedido.")
        if not isinstance(dados, dict):
            return falhou(estado, "A resposta precisa ser um objeto JSON com 'sql' ou 'recusa'.")
        if dados.get("recusa"):
            return {"recusa": dados["recusa"], "erro": None}
        if dados.get("sql"):
            return {"sql": dados["sql"], "erro": None}
        return falhou(estado, "O JSON veio sem 'sql' e sem 'recusa'.")

    def conferir(estado: Estado) -> dict:
        try:
            return {"sql_pronta": conferir_consulta(estado["sql"], conexao)}
        except ConsultaRecusada as recusa:
            return falhou(estado, str(recusa))
        except sqlite3.Error as erro:  # sintaxe errada, coluna que não existe...
            return falhou(estado, f"Erro do SQLite: {erro}")

    def executar(estado: Estado) -> dict:
        try:
            cursor = conexao.execute(estado["sql_pronta"])
            linhas = cursor.fetchall()
        except sqlite3.Error as erro:
            return falhou(estado, f"Erro do SQLite ao executar: {erro}")
        if not linhas:
            return falhou(estado, "A consulta não devolveu nenhuma linha. Confira filtros e valores.")
        colunas = [c[0] for c in cursor.description]
        return {"colunas": colunas, "resultado": linhas}

    def responder(estado: Estado) -> dict:
        prompt = PROMPT_RESPONDER.format(
            pergunta=estado["pergunta"],
            sql=estado["sql"],
            colunas=estado["colunas"],
            linhas=estado["resultado"][:MAX_LINHAS_NO_PROMPT],
        )
        texto = chamar_modelo(prompt, None).strip()
        resposta = f"{texto}\n\nConsulta usada:\n{estado['sql']}"
        return {"resposta": resposta, "historico": [
            {"pergunta": estado["pergunta"], "sql": estado["sql"], "resposta": texto}]}

    def recusar(estado: Estado) -> dict:
        resposta = f"Não posso responder a essa pergunta: {estado['recusa']}"
        return {"resposta": resposta, "historico": [
            {"pergunta": estado["pergunta"], "sql": None, "resposta": resposta}]}

    def desistir(estado: Estado) -> dict:
        resposta = (
            f"Não consegui responder depois de {MAX_TENTATIVAS} tentativas. "
            f"Último problema: {estado['erro']}\nÚltima consulta: {estado['sql']}"
        )
        return {"resposta": resposta, "historico": [
            {"pergunta": estado["pergunta"], "sql": estado["sql"], "resposta": "não consegui responder"}]}

    # --- Arestas condicionais: decidem o próximo nó olhando o estado ---
    def depois_de_falha_ou(proximo: str):
        def rota(estado: Estado) -> str:
            if estado["erro"] is None:
                return proximo
            if estado["tentativas"] >= MAX_TENTATIVAS:
                return "desistir"
            return "gerar_sql"
        return rota

    def depois_de_gerar(estado: Estado) -> str:
        if estado["recusa"]:
            return "recusar"
        return depois_de_falha_ou("conferir")(estado)

    grafo = StateGraph(Estado)
    for nome, funcao in [("gerar_sql", gerar_sql), ("conferir", conferir), ("executar", executar),
                         ("responder", responder), ("recusar", recusar), ("desistir", desistir)]:
        grafo.add_node(nome, funcao)

    grafo.add_edge(START, "gerar_sql")
    grafo.add_conditional_edges("gerar_sql", depois_de_gerar, ["conferir", "recusar", "gerar_sql", "desistir"])
    grafo.add_conditional_edges("conferir", depois_de_falha_ou("executar"), ["executar", "gerar_sql", "desistir"])
    grafo.add_conditional_edges("executar", depois_de_falha_ou("responder"), ["responder", "gerar_sql", "desistir"])
    for fim in ("responder", "recusar", "desistir"):
        grafo.add_edge(fim, END)

    # InMemorySaver guarda o estado de cada conversa (thread_id) enquanto o programa roda.
    return grafo.compile(checkpointer=InMemorySaver())


# ==============================================================================
# PASSO 6: Fazer uma pergunta (começo limpo a cada pergunta, histórico mantido)
# ==============================================================================
def perguntar(agente, pergunta: str, conversa: str) -> dict:
    """Roda o grafo para uma pergunta. conversa = thread_id: mesma conversa, mesma memória."""
    entrada = {
        "pergunta": pergunta, "sql": None, "sql_pronta": None, "colunas": None,
        "resultado": None, "erro": None, "tentativas": 0, "recusa": None, "resposta": None,
        "historico": [],  # [] não apaga nada: com operator.add, soma uma lista vazia ao histórico
    }
    return agente.invoke(entrada, config={"configurable": {"thread_id": conversa}})


def main() -> None:
    conexao = abrir_conexao_leitura(str(CAMINHO_BANCO))
    agente = construir_agente(conexao)
    conversa = str(uuid.uuid4())
    print("Prumo v2 — pergunte sobre os tickets da Vereda. Digite 'sair' para encerrar.")
    while True:
        pergunta = input("\nPergunta: ").strip()
        if pergunta.lower() in ("sair", "exit", ""):
            break
        estado = perguntar(agente, pergunta, conversa)
        print(f"\n{estado['resposta']}")
    conexao.close()


if __name__ == "__main__":
    main()
