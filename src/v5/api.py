"""API do Prumo: /sugerir (v3 com defesa), /classificar (v1 com defesa) e /perguntar (v2).

Caminho de um pedido: conferir a chave → mascarar dado pessoal → reservar a chamada no limite →
chamar o modelo. Os prompts são os mesmos da v4; a API não muda o comportamento medido.

Uso local (na raiz do projeto, com o Postgres no ar e as chaves no .env):
    PYTHONPATH=src/v1:src/v2:src/v3:src/v4:src/v5 uvicorn api:app --reload
"""

import os
import uuid
from dataclasses import dataclass
from functools import lru_cache
from typing import Callable, Literal

import psycopg
from fastapi import Depends, FastAPI, HTTPException
from fastapi.responses import JSONResponse
from google import genai
from google.genai import types
from pydantic import BaseModel, Field

from acesso import exigir, ler_chaves
from agente import perguntar as perguntar_ao_agente
from agente_postgres import construir_agente_postgres
from buscar_postgres import buscar_no_postgres
from classificar import ESQUEMA_RESPOSTA as ESQUEMA_V1
from classificar import RespostaInvalida, validar_resposta
from defesa import montar_prompt_v1_defendido, responder_defendido
from guardrail_postgres import consultar
from limite import LimiteAtingido, reservar_chamada
from mascara import mascarar
from observabilidade import ERRO_DA_API, FALHA_DE_CONEXAO, embeddings_observados, gemini_observado, rastrear

MAXIMO_CARACTERES = 1000
SEGUNDOS_POR_CHAMADA = 20  # falha rápida: há uma pessoa esperando (a espera longa da v4 é para avaliação)
TENTE_DE_NOVO = "O serviço está indisponível agora. Tente de novo em instantes."


# ==============================================================================
# PASSO 1: O que a API usa por fora (os testes trocam por versões de mentira)
# ==============================================================================
@lru_cache
def cliente_gemini() -> genai.Client:
    return genai.Client(api_key=os.environ["GEMINI_API_KEY"],
                        http_options=types.HttpOptions(timeout=SEGUNDOS_POR_CHAMADA * 1000))


def _buscar(mensagem: str) -> list[dict]:
    return buscar_no_postgres(
        mensagem, gerar_embeddings=lambda textos: embeddings_observados(textos, cliente=cliente_gemini()))


def _chamar_modelo(prompt: str, esquema: dict | None = None, nome: str = "gemini") -> str:
    return gemini_observado(prompt, esquema, nome=nome, cliente=cliente_gemini())


@dataclass
class Servicos:
    buscar: Callable = _buscar
    chamar_modelo: Callable = _chamar_modelo
    reservar: Callable = reservar_chamada
    consultar: Callable = consultar


# ==============================================================================
# PASSO 2: O formato dos pedidos e das respostas
# ==============================================================================
class Mensagem(BaseModel):
    mensagem: str = Field(min_length=1, max_length=MAXIMO_CARACTERES, description="A mensagem do cliente",
                          examples=["perdi meu cartão, quanto custa outro?"])


class Fonte(BaseModel):
    id: str
    titulo: str


class Sugestao(BaseModel):
    situacao: Literal["sugestao", "nao_encontrei", "nao_usar"]
    resposta: str | None = Field(description="Só vem quando a situação é 'sugestao'. O atendente confere e envia.")
    fontes: list[Fonte]
    aviso: str | None
    dado_pessoal_mascarado: bool


class Classificacao(BaseModel):
    tema: str
    urgencia: str
    sentimento: str
    dado_pessoal_mascarado: bool


class Pergunta(BaseModel):
    pergunta: str = Field(min_length=1, max_length=MAXIMO_CARACTERES, examples=["Quantos tickets de cartão existem?"])
    conversa: str | None = Field(default=None, description="O número devolvido na pergunta anterior, para continuar")


class RespostaDaGestao(BaseModel):
    resposta: str
    consulta: str | None = Field(description="O SQL usado, para conferir")
    conversa: str


# ==============================================================================
# PASSO 3: As rotas
# ==============================================================================
def criar_app(servicos: Servicos | None = None, chaves: dict[str, str] | None = None) -> FastAPI:
    servicos = servicos or Servicos()
    chaves = chaves or ler_chaves()
    app = FastAPI(
        title="Prumo",
        version="5.0",
        description="Copiloto de atendimento da Vereda, uma fintech **fictícia**. "
                    "Todas as rotas, menos `/saude`, exigem uma chave. Não envie dados reais de clientes.",
    )

    def modelo_contado(nome: str) -> Callable:
        """Para a v2: cada chamada reserva a sua vaga no limite da gestão."""
        def chamar(prompt, esquema=None):
            servicos.reservar("gestao")
            return servicos.chamar_modelo(prompt, esquema, nome=nome)
        return chamar

    agente = construir_agente_postgres(modelo_contado("v5-perguntar"), servicos.consultar)
    conversas: set[str] = set()  # só as abertas por esta API; somem quando ela reinicia

    @app.get("/saude", tags=["serviço"], summary="Diz se a API está no ar")
    def saude() -> dict:
        return {"situacao": "no ar"}

    @app.post("/sugerir", tags=["atendimento"], summary="Sugere uma resposta citando a política da Vereda",
              dependencies=[Depends(exigir("atendimento", chaves))])
    def sugerir(pedido: Mensagem) -> Sugestao:
        texto = mascarar(pedido.mensagem)
        servicos.reservar("atendimento")  # antes da busca, que também chama o provedor
        with rastrear("api-sugerir", texto, {"versao": "v5"}) as trace:
            saida = responder_defendido(
                texto, buscar_trechos=servicos.buscar,
                chamar_modelo=lambda p, e=None: servicos.chamar_modelo(p, e, nome="v5-sugerir"))
            trace.update(output={c: saida[c] for c in ("resposta", "ids_citados", "valida", "motivo")})
        mascarado = texto != pedido.mensagem
        if not saida["valida"]:
            # o texto reprovado não sai da API: pode ter dado pessoal ou valor inventado
            return Sugestao(situacao="nao_usar", resposta=None, fontes=[], dado_pessoal_mascarado=mascarado,
                            aviso=f"Não usar: {saida['motivo']}. Pesquise a regra como hoje.")
        if not saida["encontrou"]:
            return Sugestao(situacao="nao_encontrei", resposta=None, fontes=[], dado_pessoal_mascarado=mascarado,
                            aviso="Regra não encontrada nas políticas. Não responda de memória: consulte a supervisão.")
        titulos = {t["id"]: t["titulo"] for t in saida["trechos"]}
        return Sugestao(situacao="sugestao", resposta=saida["resposta"], aviso=None,
                        dado_pessoal_mascarado=mascarado,
                        fontes=[Fonte(id=i, titulo=titulos[i]) for i in saida["ids_citados"]])

    @app.post("/classificar", tags=["atendimento"], summary="Classifica tema, urgência e sentimento",
              dependencies=[Depends(exigir("atendimento", chaves))])
    def classificar(pedido: Mensagem) -> Classificacao:
        texto = mascarar(pedido.mensagem)
        servicos.reservar("atendimento")
        with rastrear("api-classificar", texto, {"versao": "v5"}) as trace:
            rotulos = validar_resposta(
                servicos.chamar_modelo(montar_prompt_v1_defendido(texto), ESQUEMA_V1, nome="v5-classificar"))
            trace.update(output=rotulos)
        return Classificacao(**rotulos, dado_pessoal_mascarado=texto != pedido.mensagem)

    @app.post("/perguntar", tags=["gestão"], summary="Responde a uma pergunta sobre os chamados",
              dependencies=[Depends(exigir("gestao", chaves))])
    def perguntar(pedido: Pergunta) -> RespostaDaGestao:
        if pedido.conversa is not None and pedido.conversa not in conversas:
            raise HTTPException(404, "Conversa não encontrada: o serviço pode ter reiniciado. "
                                     "Comece sem o campo conversa.")
        conversa = pedido.conversa or str(uuid.uuid4())
        texto = mascarar(pedido.pergunta)
        with rastrear("api-perguntar", texto, {"versao": "v5"}) as trace:
            estado = perguntar_ao_agente(agente, texto, conversa)
            trace.update(output={"resposta": estado["resposta"], "sql": estado["sql"]})
        conversas.add(conversa)
        return RespostaDaGestao(resposta=estado["resposta"], conversa=conversa,
                                consulta=estado["sql"] if estado["resultado"] else None)

    # --- Erros: a pessoa recebe um aviso claro, sem detalhe interno ---
    @app.exception_handler(LimiteAtingido)
    def limite_atingido(_pedido, erro: LimiteAtingido):
        espera = {"Retry-After": "60"} if erro.periodo == "minuto" else {}
        return JSONResponse(status_code=429, content={"detail": str(erro)}, headers=espera)

    def indisponivel(_pedido, erro: Exception):
        print(f"Serviço externo falhou: {type(erro).__name__}", flush=True)  # sem a mensagem do cliente
        return JSONResponse(status_code=503, content={"detail": TENTE_DE_NOVO})

    for tipo in (psycopg.Error, RespostaInvalida, *ERRO_DA_API, *FALHA_DE_CONEXAO):
        app.add_exception_handler(tipo, indisponivel)
    return app


def __getattr__(nome: str):
    """`uvicorn api:app` cria a API aqui; importar o módulo num teste não exige chaves."""
    if nome == "app":
        globals()["app"] = criar_app()
        return globals()["app"]
    raise AttributeError(nome)
