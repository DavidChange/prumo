"""Observabilidade da v4: registra no LangFuse as chamadas ao Gemini das versões 1 a 3.

As versões 1, 2 e 3 não são alteradas. Este módulo oferece versões "observadas" das
funções que chamam o provedor, com a mesma assinatura e o mesmo comportamento:

- gemini_observado(prompt, esquema)  → entra no lugar do chamar_modelo da v2 e da v3,
                                        e é usado com o prompt e o validador da v1;
- embeddings_observados(textos)      → entra no lugar do gerar_embeddings da v3;
- rastrear(nome, entrada)            → abre um trace por execução (um ticket, uma pergunta,
                                        uma mensagem), com as chamadas dentro dele.

Sem as chaves do LangFuse no ambiente, nada é registrado e tudo funciona igual.
"""

import os
import time
from contextlib import contextmanager
from pathlib import Path
from typing import Callable, Optional

import httpx
import httpx2
from dotenv import load_dotenv
from google import genai
from google.genai import errors, types
from langfuse import Langfuse

# ==============================================================================
# PASSO 1: Modelos e preços (os mesmos modelos da v1 à v3)
# ==============================================================================
RAIZ_PROJETO = Path(__file__).resolve().parent.parent.parent
load_dotenv(RAIZ_PROJETO / ".env")  # GEMINI_API_KEY e chaves do LangFuse; nunca no código

MODELO_TEXTO = "gemini-3.1-flash-lite"
MODELO_EMBEDDING = "gemini-embedding-2"
MODELO_JUIZ = "gemini-3.8-flash"  # diferente do modelo julgado (decisão da v4)
TAMANHO_LOTE = 20  # igual ao da v3

# Preço pago em US$ por 1 milhão de tokens. Conferido em 15/12/2026 (Flash-Lite)
# e em 14/12/2026 (embedding). Se o Google mudar o preço, atualizar aqui e a data.
# Juiz: preço promocional até 31/12/2026, conferido em 15/12 em sites de terceiros;
# a partir de 01/01/2027 passa a 1.50 (entrada) e 7.50 (saída).
PRECOS_POR_MILHAO = {
    MODELO_TEXTO: {"input": 0.25, "output": 1.50},
    MODELO_EMBEDDING: {"input": 0.20, "output": 0.0},
    MODELO_JUIZ: {"input": 0.75, "output": 3.75},
}


# ==============================================================================
# PASSO 2: Tokens e custo
# ==============================================================================
def tokens_da_resposta(resposta) -> Optional[dict]:
    """Tokens de entrada e de saída informados pelo Gemini, ou None se ele não informou.

    Os tokens de raciocínio (thoughts) são cobrados como saída, então entram na saída.
    """
    uso = getattr(resposta, "usage_metadata", None)
    if uso is None or getattr(uso, "prompt_token_count", None) is None:
        return None
    saida = (
        (getattr(uso, "candidates_token_count", None) or 0)
        + (getattr(uso, "response_token_count", None) or 0)
        + (getattr(uso, "thoughts_token_count", None) or 0)
    )
    return {"input": uso.prompt_token_count, "output": saida}


def calcular_custo(modelo: str, tokens: Optional[dict]) -> Optional[dict]:
    """Custo em US$ a partir dos tokens. Sem tokens, devolve None (não inventa número)."""
    if tokens is None:
        return None
    preco = PRECOS_POR_MILHAO[modelo]
    entrada = tokens["input"] * preco["input"] / 1_000_000
    saida = tokens["output"] * preco["output"] / 1_000_000
    return {"input": entrada, "output": saida, "total": entrada + saida}


# ==============================================================================
# PASSO 3: Cliente do LangFuse (desligado quando não há chaves)
# ==============================================================================
class _RegistroDesligado:
    """Faz o papel de uma observação do LangFuse sem registrar nada."""

    def update(self, **kwargs):
        return self


@contextmanager
def _sem_registro():
    yield _RegistroDesligado()


_cliente_padrao: Optional[Langfuse] = None


def abrir_langfuse() -> Optional[Langfuse]:
    """O cliente do LangFuse, criado uma vez. None quando não há chaves no ambiente."""
    global _cliente_padrao
    if not (os.environ.get("LANGFUSE_PUBLIC_KEY") and os.environ.get("LANGFUSE_SECRET_KEY")):
        return None
    if _cliente_padrao is None:
        _cliente_padrao = Langfuse()
    return _cliente_padrao


def _observacao(langfuse: Optional[Langfuse], **kwargs):
    if langfuse is None:
        return _sem_registro()
    return langfuse.start_as_current_observation(**kwargs)


def encerrar(langfuse: Optional[Langfuse] = None) -> None:
    """Envia o que ainda estiver na fila. Chamar no fim de cada script."""
    langfuse = langfuse or abrir_langfuse()
    if langfuse is not None:
        langfuse.flush()


# ==============================================================================
# PASSO 4: Um trace por execução
# ==============================================================================
@contextmanager
def rastrear(nome: str, entrada=None, metadados: Optional[dict] = None, langfuse="padrao"):
    """Abre um trace. Uso: with rastrear("v3-resposta", mensagem) as trace: ...; trace.update(output=...)"""
    langfuse = abrir_langfuse() if langfuse == "padrao" else langfuse
    with _observacao(langfuse, as_type="span", name=nome, input=entrada, metadata=metadados) as trace:
        yield trace


# ==============================================================================
# PASSO 5: Chamada ao Gemini observada (mesma assinatura do chamar_modelo da v2 e da v3)
# ==============================================================================
def gemini_observado(
    prompt: str,
    esquema: Optional[dict] = None,
    *,
    nome: str = "gemini",
    modelo: str = MODELO_TEXTO,
    cliente=None,
    langfuse="padrao",
) -> str:
    """Mesma chamada da v1 à v3 (temperatura 0; JSON quando há esquema), registrada no LangFuse.

    O modelo padrão é o das versões 1 a 3; só o juiz da v4 passa outro.
    """
    langfuse = abrir_langfuse() if langfuse == "padrao" else langfuse
    config = {"temperature": 0}
    if esquema:
        config.update({"response_mime_type": "application/json", "response_schema": esquema})
    with _observacao(
        langfuse, as_type="generation", name=nome, model=modelo,
        input=prompt, model_parameters={"temperature": 0},
    ) as geracao:
        if cliente is None:
            cliente = genai.Client(api_key=os.environ["GEMINI_API_KEY"])
        resposta = cliente.models.generate_content(model=modelo, contents=prompt, config=config)
        tokens = tokens_da_resposta(resposta)
        geracao.update(
            output=resposta.text,
            usage_details=tokens,
            cost_details=calcular_custo(modelo, tokens),
        )
    return resposta.text


# ==============================================================================
# PASSO 6: Embeddings observados (mesma assinatura do gerar_embeddings da v3)
# ==============================================================================
def embeddings_observados(textos: list[str], *, cliente=None, langfuse="padrao") -> list[list[float]]:
    """Um vetor por texto, na mesma ordem, com cada texto no seu próprio Content (regra da v3).

    Se o Gemini não informar os tokens, o custo fica como não informado.
    """
    langfuse = abrir_langfuse() if langfuse == "padrao" else langfuse
    if cliente is None:
        cliente = genai.Client(api_key=os.environ["GEMINI_API_KEY"])
    vetores = []
    for inicio in range(0, len(textos), TAMANHO_LOTE):
        lote = textos[inicio : inicio + TAMANHO_LOTE]
        with _observacao(
            langfuse, as_type="embedding", name="embeddings", model=MODELO_EMBEDDING,
            input=lote, metadata={"textos": len(lote)},
        ) as observacao:
            conteudos = [types.Content(parts=[types.Part(text=texto)]) for texto in lote]
            resposta = cliente.models.embed_content(model=MODELO_EMBEDDING, contents=conteudos)
            if len(resposta.embeddings) != len(lote):
                raise ValueError(
                    f"Pedi {len(lote)} vetores e recebi {len(resposta.embeddings)}: "
                    "os textos podem ter sido somados num vetor só."
                )
            tokens = tokens_da_resposta(resposta)
            observacao.update(
                output=f"{len(lote)} vetores",
                usage_details=tokens,
                cost_details=calcular_custo(MODELO_EMBEDDING, tokens),
            )
        vetores.extend(list(e.values) for e in resposta.embeddings)
    return vetores


# ==============================================================================
# PASSO 7: Esperar quando o serviço do Google está fora do ar (o SDK não faz isso por padrão)
# ==============================================================================
SERVICO_FORA_DO_AR = (500, 503)
# Conexão derrubada, recusada ou sem resposta. O SDK pode usar qualquer uma das duas bibliotecas.
FALHA_DE_CONEXAO = (httpx.TransportError, httpx2.TransportError)
ESPERAS_SEGUNDOS = (60, 120, 300, 600, 900)  # espera cada vez mais (33 min ao todo)


def chamar_com_espera(funcao: Callable, rotulo: str, esperas: tuple = ESPERAS_SEGUNDOS):
    """Serviço fora do ar ou conexão derrubada: espera e tenta de novo. Outros erros sobem na hora."""
    for espera in esperas:
        try:
            return funcao()
        except errors.APIError as erro:
            if erro.code not in SERVICO_FORA_DO_AR:
                raise
            problema = f"serviço fora do ar (erro {erro.code})"
        except FALHA_DE_CONEXAO as erro:
            problema = f"conexão falhou ({type(erro).__name__})"
        print(f"{rotulo}: {problema}, nova tentativa em {espera} s", flush=True)
        time.sleep(espera)
    return funcao()  # última tentativa
