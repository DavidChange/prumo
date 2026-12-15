"""Testes da observabilidade da v4 (sem API e sem mandar nada para a internet).

Os registros do LangFuse vão para uma lista na memória (InMemorySpanExporter),
e o Gemini é trocado por um cliente de mentira.
"""

import json
from types import SimpleNamespace

import pytest
from google.genai import types
from langfuse import Langfuse
from opentelemetry.sdk.trace.export.in_memory_span_exporter import InMemorySpanExporter

import observabilidade
from observabilidade import (
    calcular_custo,
    embeddings_observados,
    gemini_observado,
    rastrear,
    tokens_da_resposta,
)


# ------------------------------------------------------------------------------
# Peças de mentira
# ------------------------------------------------------------------------------
class GeminiDeMentira:
    """Imita cliente.models do google-genai e guarda cada chamada."""

    def __init__(self, texto='{"ok": true}', uso=None, vetores_por_chamada=None):
        self.texto = texto
        self.uso = uso
        self.vetores_por_chamada = vetores_por_chamada
        self.chamadas = []
        self.models = self

    def generate_content(self, model, contents, config):
        self.chamadas.append({"model": model, "contents": contents, "config": config})
        return SimpleNamespace(text=self.texto, usage_metadata=self.uso)

    def embed_content(self, model, contents):
        self.chamadas.append({"model": model, "contents": contents})
        quantidade = self.vetores_por_chamada or len(contents)
        return SimpleNamespace(
            embeddings=[SimpleNamespace(values=[float(i)]) for i in range(quantidade)],
            usage_metadata=self.uso,
        )


def uso(entrada, saida, raciocinio=None):
    return SimpleNamespace(prompt_token_count=entrada, candidates_token_count=saida,
                           thoughts_token_count=raciocinio)


_contador = 0


@pytest.fixture
def langfuse_na_memoria():
    """Um cliente do LangFuse que grava numa lista em vez de enviar pela internet."""
    global _contador
    _contador += 1  # chave pública diferente a cada teste: o SDK reaproveita clientes com a mesma chave
    exportador = InMemorySpanExporter()
    cliente = Langfuse(public_key=f"pk-teste-{_contador}", secret_key="sk-teste",
                       base_url="http://localhost:9", span_exporter=exportador)
    return cliente, exportador


def registros(cliente, exportador):
    cliente.flush()
    return {s.name: dict(s.attributes) for s in exportador.get_finished_spans()}


# ------------------------------------------------------------------------------
# Tokens e custo (conta à mão)
# ------------------------------------------------------------------------------
def test_custo_calculado_a_mao():
    # 1.000 tokens de entrada a US$ 0,25/milhão = 0,00025; 200 de saída a US$ 1,50/milhão = 0,0003
    custo = calcular_custo("gemini-3.1-flash-lite", {"input": 1000, "output": 200})
    assert custo == pytest.approx({"input": 0.00025, "output": 0.0003, "total": 0.00055})


def test_sem_tokens_o_custo_fica_nao_informado():
    assert calcular_custo("gemini-3.1-flash-lite", None) is None


def test_tokens_de_raciocinio_contam_como_saida():
    assert tokens_da_resposta(SimpleNamespace(usage_metadata=uso(100, 20, 30))) == {"input": 100, "output": 50}


def test_resposta_sem_informacao_de_tokens():
    assert tokens_da_resposta(SimpleNamespace(usage_metadata=None)) is None


# ------------------------------------------------------------------------------
# gemini_observado: mesmo comportamento da v1 à v3
# ------------------------------------------------------------------------------
def test_mesma_chamada_e_mesmo_texto_que_a_funcao_original():
    gemini = GeminiDeMentira(texto="resposta do modelo")
    esquema = {"type": "OBJECT"}
    texto = gemini_observado("meu prompt", esquema, cliente=gemini, langfuse=None)
    assert texto == "resposta do modelo"
    assert gemini.chamadas == [{
        "model": "gemini-3.1-flash-lite",
        "contents": "meu prompt",
        "config": {"temperature": 0, "response_mime_type": "application/json", "response_schema": esquema},
    }]


def test_sem_esquema_nao_pede_json():
    gemini = GeminiDeMentira()
    gemini_observado("p", None, cliente=gemini, langfuse=None)
    assert gemini.chamadas[0]["config"] == {"temperature": 0}


def test_registra_modelo_entrada_saida_tokens_e_custo(langfuse_na_memoria):
    cliente, exportador = langfuse_na_memoria
    gemini = GeminiDeMentira(texto="saída", uso=uso(1000, 200))
    gemini_observado("entrada", None, nome="v3-resposta", cliente=gemini, langfuse=cliente)
    r = registros(cliente, exportador)["v3-resposta"]
    assert r["langfuse.observation.type"] == "generation"
    assert r["langfuse.observation.model.name"] == "gemini-3.1-flash-lite"
    assert r["langfuse.observation.input"] == "entrada"
    assert r["langfuse.observation.output"] == "saída"
    assert json.loads(r["langfuse.observation.usage_details"]) == {"input": 1000, "output": 200}
    assert json.loads(r["langfuse.observation.cost_details"])["total"] == pytest.approx(0.00055)


def test_trace_contem_a_chamada(langfuse_na_memoria):
    cliente, exportador = langfuse_na_memoria
    with rastrear("v1-ticket", "texto do ticket", langfuse=cliente) as trace:
        gemini_observado("p", None, nome="v1-classificar", cliente=GeminiDeMentira(), langfuse=cliente)
        trace.update(output="classificado")
    cliente.flush()
    por_nome = {s.name: s for s in exportador.get_finished_spans()}
    assert por_nome["v1-classificar"].parent.span_id == por_nome["v1-ticket"].context.span_id


def test_sem_chaves_do_langfuse_tudo_funciona(monkeypatch):
    monkeypatch.delenv("LANGFUSE_PUBLIC_KEY", raising=False)
    monkeypatch.delenv("LANGFUSE_SECRET_KEY", raising=False)
    monkeypatch.setattr(observabilidade, "_cliente_padrao", None)
    assert observabilidade.abrir_langfuse() is None
    with rastrear("v3-resposta", "mensagem") as trace:
        texto = gemini_observado("p", None, cliente=GeminiDeMentira(texto="ok"))
        trace.update(output=texto)
    assert texto == "ok"


# ------------------------------------------------------------------------------
# embeddings_observados: mesma regra da v3
# ------------------------------------------------------------------------------
def test_embeddings_um_content_por_texto_e_em_lotes_de_20():
    gemini = GeminiDeMentira()
    vetores = embeddings_observados([f"t{i}" for i in range(45)], cliente=gemini, langfuse=None)
    assert [len(c["contents"]) for c in gemini.chamadas] == [20, 20, 5]
    assert all(isinstance(c, types.Content) for c in gemini.chamadas[0]["contents"])
    assert len(vetores) == 45


def test_embeddings_erro_se_vierem_menos_vetores():
    with pytest.raises(ValueError, match="Pedi 3 vetores e recebi 1"):
        embeddings_observados(["a", "b", "c"], cliente=GeminiDeMentira(vetores_por_chamada=1), langfuse=None)


def test_embeddings_sem_tokens_registra_sem_custo(langfuse_na_memoria):
    cliente, exportador = langfuse_na_memoria
    embeddings_observados(["a", "b"], cliente=GeminiDeMentira(uso=None), langfuse=cliente)
    r = registros(cliente, exportador)["embeddings"]
    assert r["langfuse.observation.type"] == "embedding"
    assert "langfuse.observation.cost_details" not in r
