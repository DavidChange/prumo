"""Classifica tickets da Vereda com o Gemini: tema, urgência e sentimento em JSON validado.

Classifica os 100 tickets do gabarito e grava as respostas em resultados/v1/.
Uso (na raiz do projeto, com o .venv ativo):
    python src/v1/classificar.py              # prompt v1
    python src/v1/classificar.py --prompt v2  # prompt v2
"""

import argparse
import json
import os
import time
from pathlib import Path

import pandas as pd
from dotenv import load_dotenv
from google import genai

# ==============================================================================
# PASSO 1: Caminhos, chave de API e modelo
# ==============================================================================
# Este script fica em src/v1/, então são três .parent até a raiz do projeto.
RAIZ_PROJETO = Path(__file__).resolve().parent.parent.parent
CAMINHO_GABARITO = RAIZ_PROJETO / "data" / "v1" / "gabarito.csv"

# load_dotenv lê o arquivo .env da raiz e coloca GEMINI_API_KEY nas variáveis de ambiente.
# A chave nunca aparece no código.
load_dotenv(RAIZ_PROJETO / ".env")

MODELO = "gemini-3.1-flash-lite"

# ==============================================================================
# PASSO 2: Valores permitidos (os mesmos de docs/v1/criterios_de_rotulagem.md)
# ==============================================================================
TEMAS = ["pix", "cartao", "conta", "contestacao_fraude", "outro"]
URGENCIAS = ["alta", "media", "baixa"]
SENTIMENTOS = ["negativo", "neutro", "positivo"]

PERMITIDOS = {"tema": TEMAS, "urgencia": URGENCIAS, "sentimento": SENTIMENTOS}

# ==============================================================================
# PASSO 3: Prompts (versão 1 e versão 2)
# ==============================================================================
# {texto} é trocado pelo texto do ticket na hora da chamada.
PROMPT_V1 = """Você faz a triagem de mensagens de clientes da Vereda, uma fintech de conta digital, Pix e cartão de crédito.
Classifique a mensagem abaixo em três campos: tema, urgencia e sentimento.

TEMA (escolha um só):
- pix: envio, recebimento, chave, limite, agendamento ou erro de Pix e transferências
- cartao: cartão físico ou virtual: entrega, desbloqueio, senha, limite, fatura, compra negada
- conta: acesso ao app, cadastro, identidade, saldo, extrato, tarifas, encerramento
- contestacao_fraude: compra ou saque não reconhecido, golpe, cobrança duplicada ou indevida, pedido de estorno, celular ou cartão roubado
- outro: não é sobre nenhum dos temas acima (vagas, investimentos, câmbio, elogio sem pedido, horário de agência)
Se houver dois assuntos, vale o que exige ação primeiro. Suspeita de fraude ou golpe tem prioridade sobre qualquer outro assunto.

URGENCIA:
- alta: dinheiro saindo ou perdido agora, fraude ou golpe em andamento, ou cliente sem acesso ao próprio dinheiro com necessidade para hoje
- media: problema real que precisa de ação, mas sem perda imediata
- baixa: dúvida, pedido de informação ou solicitação sem prazo

SENTIMENTO:
- negativo: reclamação, irritação, desespero ou ironia
- neutro: pedido ou pergunta sem emoção clara
- positivo: elogio ou agradecimento sincero

Mensagem do cliente:
\"\"\"{texto}\"\"\"
"""

# Prompt v2 = v1 + duas regras, criadas a partir dos erros do v1:
# - sentimento: o v1 puxou 15 tickets neutros para negativo (confundiu problema com tom);
# - urgência: o v1 exagerou a urgência 13 vezes e subestimou 4.
# O resto do texto é idêntico, para a comparação medir só o efeito dessas duas regras.
PROMPT_V2 = PROMPT_V1.replace(
    "- positivo: elogio ou agradecimento sincero\n",
    "- positivo: elogio ou agradecimento sincero\n"
    "Julgue o tom de quem escreve, não a gravidade do problema. Relatar um problema ou "
    "perguntar sobre ele, sem irritação, desespero ou ironia, é neutro.\n",
).replace(
    "- baixa: dúvida, pedido de informação ou solicitação sem prazo\n",
    "- baixa: dúvida, pedido de informação ou solicitação sem prazo\n"
    "Avalie a urgência pelos fatos (dinheiro saindo agora, golpe em andamento, necessidade "
    "para hoje), não pelo tom alarmado da mensagem.\n",
)
assert PROMPT_V2 != PROMPT_V1 and PROMPT_V2.count("Julgue o tom") == 1

PROMPTS = {"v1": PROMPT_V1, "v2": PROMPT_V2}

# Esquema da resposta: diz ao Gemini quais campos devolver e quais valores são aceitos.
ESQUEMA_RESPOSTA = {
    "type": "OBJECT",
    "properties": {
        "tema": {"type": "STRING", "enum": TEMAS},
        "urgencia": {"type": "STRING", "enum": URGENCIAS},
        "sentimento": {"type": "STRING", "enum": SENTIMENTOS},
    },
    "required": ["tema", "urgencia", "sentimento"],
}


# ==============================================================================
# PASSO 4: Chamar o modelo (a única função que conhece o provedor)
# ==============================================================================
def chamar_gemini(texto: str, versao_prompt: str = "v1") -> str:
    """Envia um ticket ao Gemini e devolve a resposta crua (texto que deveria ser JSON)."""
    cliente = genai.Client(api_key=os.environ["GEMINI_API_KEY"])
    resposta = cliente.models.generate_content(
        model=MODELO,
        contents=PROMPTS[versao_prompt].format(texto=texto),
        config={
            "response_mime_type": "application/json",
            "response_schema": ESQUEMA_RESPOSTA,
            "temperature": 0,
        },
    )
    return resposta.text


# ==============================================================================
# PASSO 5: Validar a resposta (não depende da internet; é o que o pytest vai testar)
# ==============================================================================
class RespostaInvalida(Exception):
    """A resposta do modelo não está no formato combinado."""


def validar_resposta(resposta: str) -> dict:
    """Confere se a resposta é um JSON com os 3 campos e só valores permitidos.

    Devolve um dicionário {"tema": ..., "urgencia": ..., "sentimento": ...}.
    Se algo estiver errado, levanta RespostaInvalida com o motivo.
    """
    try:
        dados = json.loads(resposta)
    except (json.JSONDecodeError, TypeError) as erro:
        raise RespostaInvalida(f"não é um JSON válido: {resposta!r}") from erro

    if not isinstance(dados, dict):
        raise RespostaInvalida(f"o JSON não é um objeto: {dados!r}")
    extras = set(dados) - set(PERMITIDOS)
    if extras:
        raise RespostaInvalida(f"campos extras não permitidos: {sorted(extras)}")

    resultado = {}
    for campo, valores in PERMITIDOS.items():
        if campo not in dados:
            raise RespostaInvalida(f"campo ausente: {campo}")
        if dados[campo] not in valores:
            raise RespostaInvalida(f"valor não permitido em {campo}: {dados[campo]!r}")
        resultado[campo] = dados[campo]
    return resultado


# ==============================================================================
# PASSO 6: Classificar os 100 tickets e salvar as respostas
# ==============================================================================
# Limite do nível gratuito no projeto prumo (conferido em 12/12/2026): 15 requisições
# por minuto e 500 por dia. 15 por minuto = 1 a cada 4 segundos; 5 segundos dá margem.
PAUSA_SEGUNDOS = 5
PASTA_RESULTADOS = RAIZ_PROJETO / "resultados" / "v1"


def rodar_todos(versao_prompt: str) -> None:
    """Classifica todos os tickets do gabarito e grava cada resposta assim que ela chega.

    Se o script parar no meio, rodar de novo retoma de onde parou:
    os tickets que já estão no arquivo de previsões não são enviados outra vez.
    """
    CAMINHO_PREVISOES = PASTA_RESULTADOS / f"previsoes_prompt_{versao_prompt}.csv"
    gabarito = pd.read_csv(CAMINHO_GABARITO)
    CAMINHO_PREVISOES.parent.mkdir(parents=True, exist_ok=True)

    if CAMINHO_PREVISOES.exists():
        feitos = set(pd.read_csv(CAMINHO_PREVISOES)["id_rotulagem"])
    else:
        feitos = set()
    pendentes = gabarito[~gabarito["id_rotulagem"].isin(feitos)]
    print(f"Prompt {versao_prompt}: {len(feitos)} já feitos, {len(pendentes)} pendentes.")

    for _, ticket in pendentes.iterrows():
        linha = {"id_rotulagem": ticket["id_rotulagem"], "tema": "", "urgencia": "",
                 "sentimento": "", "erro": ""}
        try:
            resposta = chamar_gemini(ticket["texto"], versao_prompt)
        except Exception as erro:
            # Falha na chamada (internet, limite de taxa...): para aqui, sem gravar.
            # Rodar de novo depois retoma deste ticket.
            print(f"{ticket['id_rotulagem']}: falha na chamada, parando. ({erro})")
            return
        try:
            linha.update(validar_resposta(resposta))
        except RespostaInvalida as erro:
            # Resposta fora do formato: grava como erro (conta como erro na avaliação).
            linha["erro"] = str(erro)

        # Grava uma linha por vez, para não perder nada se o script parar.
        pd.DataFrame([linha]).to_csv(CAMINHO_PREVISOES, mode="a", index=False,
                                     header=not CAMINHO_PREVISOES.exists())
        print(f"{ticket['id_rotulagem']}: {linha['tema'] or 'ERRO'}")
        time.sleep(PAUSA_SEGUNDOS)

    print(f"Pronto. Previsões em {CAMINHO_PREVISOES.relative_to(RAIZ_PROJETO)}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Classifica os tickets do gabarito com o Gemini.")
    parser.add_argument("--prompt", default="v1", choices=list(PROMPTS), help="versão do prompt")
    args = parser.parse_args()
    rodar_todos(args.prompt)
