"""Copiloto da v3: sugere ao atendente a resposta ao cliente, citando a política usada.

Fluxo: buscar os 3 trechos → montar o prompt → chamar o modelo (JSON) → conferir a citação.
O atendente sempre revisa e envia: o copiloto só sugere.

Uso (na raiz do projeto, com o .venv ativo e a coleção criada por indexar_politicas.py):
    python src/v3/responder_cliente.py "perdi meu cartão, quanto custa outro?"
"""

import json
import os
import sys
from typing import Callable, Optional

from google import genai

from buscar_trechos import buscar  # importar a busca já carrega o .env (via indexar_politicas)

# ==============================================================================
# PASSO 1: Modelo e formato da resposta
# ==============================================================================
MODELO = "gemini-3.1-flash-lite"  # o mesmo da v2
NAO_ENCONTREI = "não encontrei"

ESQUEMA_RESPOSTA = {
    "type": "OBJECT",
    "properties": {
        "encontrou": {"type": "BOOLEAN"},
        "resposta": {"type": "STRING"},
        "ids_citados": {"type": "ARRAY", "items": {"type": "STRING"}},
    },
    "required": ["encontrou", "resposta", "ids_citados"],
}


# ==============================================================================
# PASSO 2: Chamar o modelo (a única função que conhece o provedor)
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
# PASSO 3: O prompt (só os trechos recebidos contam como fonte)
# ==============================================================================
INSTRUCOES = f"""Você ajuda atendentes da Vereda, uma fintech de conta digital, Pix e cartão.
Você recebe a mensagem de um cliente e alguns trechos das políticas da Vereda.

Regras:
- Use somente os trechos abaixo. Não use o que você sabe sobre outros bancos.
- Se algum trecho responde ao que o cliente perguntou:
  "encontrou" = true; em "resposta", escreva uma sugestão curta e cordial de resposta ao cliente,
  em português, com números, prazos e valores exatamente como estão no trecho;
  em "ids_citados", liste os IDs dos trechos usados.
- Um trecho parecido que trata de outro caso (outra operação, outro tipo de cartão, outro prazo)
  não responde à pergunta.
- Se nenhum trecho responde: "encontrou" = false, "resposta" = "{NAO_ENCONTREI}", "ids_citados" = [].
- Nunca cite um ID que não esteja na lista abaixo."""


def montar_prompt(mensagem: str, trechos: list[dict]) -> str:
    linhas = [INSTRUCOES, "", f"Mensagem do cliente: {mensagem}", "", "Trechos:"]
    for t in trechos:
        linhas.append(f"[{t['id']}] {t['titulo']}: {t['texto']}")
    return "\n".join(linhas)


# ==============================================================================
# PASSO 4: Conferir a citação (código, não instrução no prompt)
# ==============================================================================
def conferir_citacao(resultado: dict, ids_recebidos: list[str]) -> dict:
    """Devolve {"valida": bool, "motivo": str ou None}.

    Inválida quando:
      1. cita um ID que não estava entre os trechos recebidos;
      2. diz que encontrou, mas não cita nenhum ID (afirma uma regra sem fonte);
      3. diz que não encontrou, mas cita ID (contradição).
    """
    citados = resultado["ids_citados"]
    fora = [i for i in citados if i not in ids_recebidos]
    if fora:
        return {"valida": False, "motivo": f"cita ID fora dos trechos recebidos: {', '.join(fora)}"}
    if resultado["encontrou"] and not citados:
        return {"valida": False, "motivo": "afirma uma regra sem citar nenhum ID"}
    if not resultado["encontrou"] and citados:
        return {"valida": False, "motivo": "diz que não encontrou, mas cita ID"}
    return {"valida": True, "motivo": None}


# ==============================================================================
# PASSO 5: Juntar tudo
# ==============================================================================
def responder(
    mensagem: str,
    buscar_trechos: Callable[[str], list[dict]] = buscar,
    chamar_modelo: Callable[[str, Optional[dict]], str] = chamar_gemini,
) -> dict:
    """Devolve a sugestão já conferida.

    {"mensagem", "trechos", "encontrou", "resposta", "ids_citados", "valida", "motivo"}
    """
    trechos = buscar_trechos(mensagem)
    texto = chamar_modelo(montar_prompt(mensagem, trechos), ESQUEMA_RESPOSTA)
    base = {"mensagem": mensagem, "trechos": trechos}
    try:
        resultado = json.loads(texto)
        resultado = {
            "encontrou": bool(resultado["encontrou"]),
            "resposta": str(resultado["resposta"]),
            "ids_citados": list(resultado["ids_citados"]),
        }
    except (json.JSONDecodeError, KeyError, TypeError):
        return {**base, "encontrou": False, "resposta": texto, "ids_citados": [],
                "valida": False, "motivo": "a resposta do modelo não veio no formato combinado"}
    conferencia = conferir_citacao(resultado, [t["id"] for t in trechos])
    return {**base, **resultado, **conferencia}


if __name__ == "__main__":
    if len(sys.argv) < 2:
        sys.exit('Uso: python src/v3/responder_cliente.py "mensagem do cliente"')
    saida = responder(sys.argv[1])
    print("Trechos encontrados:")
    for posicao, t in enumerate(saida["trechos"], start=1):
        print(f"  {posicao}. {t['id']}  distância {t['distancia']:.3f}  {t['titulo']}")
    print()
    if not saida["valida"]:
        print(f"ATENÇÃO: citação inválida, não usar ({saida['motivo']})")
    if saida["encontrou"]:
        print(f"Sugestão de resposta: {saida['resposta']}")
        print(f"Fonte: {', '.join(saida['ids_citados'])}")
    else:
        print("Não encontrei essa regra nas políticas da Vereda. Não responda de memória: consulte a supervisão.")
