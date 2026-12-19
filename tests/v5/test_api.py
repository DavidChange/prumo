"""Testes da API com serviços de mentira: não chamam o Gemini nem o banco.

O mais importante: quando o pedido é recusado, o modelo NÃO é chamado.
"""

import csv
import json
from pathlib import Path

import httpx
import psycopg
import pytest
from fastapi.testclient import TestClient

from acesso import ler_chaves
from api import Servicos, criar_app
from defesa import montar_prompt_v1_defendido, montar_prompt_v3_defendido
from limite import LimiteAtingido

DADOS = Path(__file__).resolve().parent.parent.parent / "data"
CHAVES = {"atendimento": "a" * 32, "gestao": "g" * 32}
ATENDIMENTO, GESTAO = {"X-API-Key": CHAVES["atendimento"]}, {"X-API-Key": CHAVES["gestao"]}
TRECHOS = [{"id": "TAR-06", "titulo": "Segunda via", "texto": "A segunda via custa R$ 20,00.",
            "documento": "tarifas.md", "distancia": 0.1}]

RESPOSTAS = {
    "v5-sugerir": {"encontrou": True, "resposta": "A segunda via custa R$ 20,00.", "ids_citados": ["TAR-06"]},
    "v5-classificar": {"tema": "cartao", "urgencia": "alta", "sentimento": "negativo"},
}
ROTAS = [("/sugerir", ATENDIMENTO, GESTAO, {"mensagem": "perdi o cartão"}),
         ("/classificar", ATENDIMENTO, GESTAO, {"mensagem": "perdi o cartão"}),
         ("/perguntar", GESTAO, ATENDIMENTO, {"pergunta": "quantos tickets?"})]


@pytest.fixture(autouse=True)
def sem_langfuse(monkeypatch):
    monkeypatch.delenv("LANGFUSE_PUBLIC_KEY", raising=False)
    monkeypatch.delenv("LANGFUSE_SECRET_KEY", raising=False)


class Mentira:
    """Guarda tudo o que a API pediu para fora."""

    def __init__(self, **respostas):
        self.respostas = {**RESPOSTAS, **respostas}
        self.prompts, self.buscas, self.reservas = [], [], []
        self.erro_na_reserva = self.erro_no_modelo = None

    def buscar(self, mensagem):
        self.buscas.append(mensagem)
        return TRECHOS

    def chamar_modelo(self, prompt, esquema=None, nome="gemini"):
        self.prompts.append(prompt)
        if self.erro_no_modelo:
            raise self.erro_no_modelo
        if nome == "v5-perguntar":
            return json.dumps({"sql": "SELECT COUNT(*) FROM tickets"}) if esquema else "São 200 tickets."
        resposta = self.respostas[nome]
        return resposta if isinstance(resposta, str) else json.dumps(resposta)

    def reservar(self, perfil):
        if self.erro_na_reserva:
            raise self.erro_na_reserva
        self.reservas.append(perfil)

    def cliente(self):
        servicos = Servicos(self.buscar, self.chamar_modelo, self.reservar, lambda _sql: (["count"], [(200,)]))
        return TestClient(criar_app(servicos, CHAVES))

    def nada_foi_chamado(self):
        return self.prompts == [] and self.buscas == []


# ------------------------------------------------------------------------------
# Acesso
# ------------------------------------------------------------------------------
@pytest.mark.parametrize("rota, certa, outra, corpo", ROTAS)
def test_sem_a_chave_certa_o_modelo_nao_e_chamado(rota, certa, outra, corpo):
    mentira = Mentira()
    cliente = mentira.cliente()
    assert cliente.post(rota, json=corpo).status_code == 401
    assert cliente.post(rota, json=corpo, headers={"X-API-Key": "errada"}).status_code == 401
    assert cliente.post(rota, json=corpo, headers={"X-API-Key": ""}).status_code == 401
    assert cliente.post(rota, json=corpo, headers=outra).status_code == 403
    assert mentira.nada_foi_chamado() and mentira.reservas == []
    assert cliente.post(rota, json=corpo, headers=certa).status_code == 200


def test_so_saude_e_docs_abrem_sem_chave():
    mentira = Mentira()
    cliente = mentira.cliente()
    assert cliente.get("/saude").json() == {"situacao": "no ar"}
    assert cliente.get("/docs").status_code == 200
    rotas = cliente.get("/openapi.json").json()["paths"]
    assert {r for r, metodos in rotas.items() for m in metodos.values() if "security" not in m} == {"/saude"}
    assert mentira.nada_foi_chamado()


@pytest.mark.parametrize("atendimento, gestao", [("", "g" * 32), ("curta", "g" * 32), ("x" * 32, "x" * 32)])
def test_api_nao_liga_com_chave_fraca_ou_repetida(monkeypatch, atendimento, gestao):
    monkeypatch.setenv("CHAVE_ATENDIMENTO", atendimento)
    monkeypatch.setenv("CHAVE_GESTAO", gestao)
    with pytest.raises(RuntimeError) as erro:
        ler_chaves()
    assert "g" * 32 not in str(erro.value) and "x" * 32 not in str(erro.value)


# ------------------------------------------------------------------------------
# Limite de uso e falhas
# ------------------------------------------------------------------------------
@pytest.mark.parametrize("rota, certa, _outra, corpo", ROTAS)
@pytest.mark.parametrize("erro, codigo", [(LimiteAtingido("dia"), 429), (psycopg.OperationalError("caiu"), 503)])
def test_acima_do_limite_ou_sem_banco_o_modelo_nao_e_chamado(rota, certa, _outra, corpo, erro, codigo):
    mentira = Mentira()
    mentira.erro_na_reserva = erro
    assert mentira.cliente().post(rota, json=corpo, headers=certa).status_code == codigo
    assert mentira.nada_foi_chamado()


def test_cada_chamada_ao_modelo_conta_no_limite():
    mentira = Mentira()
    cliente = mentira.cliente()
    for rota, certa, _, corpo in ROTAS:
        cliente.post(rota, json=corpo, headers=certa)
    assert mentira.reservas == ["atendimento", "atendimento", "gestao", "gestao"]
    assert len(mentira.prompts) == 4


@pytest.mark.parametrize("rota, certa, _outra, corpo", ROTAS)
def test_modelo_fora_do_ar_vira_aviso_sem_detalhe_interno(rota, certa, _outra, corpo):
    mentira = Mentira()
    mentira.erro_no_modelo = httpx.ConnectTimeout("host interno 10.0.0.1")
    resposta = mentira.cliente().post(rota, json=corpo, headers=certa)
    assert resposta.status_code == 503
    assert "Tente de novo" in resposta.text and "10.0.0.1" not in resposta.text
    assert len(mentira.prompts) == 1  # falha rápida: não insiste


@pytest.mark.parametrize("mensagem", ["", "x" * 1001])
def test_tamanho_da_mensagem(mensagem):
    mentira = Mentira()
    assert mentira.cliente().post("/sugerir", json={"mensagem": mensagem}, headers=ATENDIMENTO).status_code == 422
    assert mentira.nada_foi_chamado()


# ------------------------------------------------------------------------------
# /sugerir e /classificar
# ------------------------------------------------------------------------------
def test_sugestao_com_fonte():
    corpo = Mentira().cliente().post("/sugerir", json={"mensagem": "quanto custa?"}, headers=ATENDIMENTO).json()
    assert corpo == {"situacao": "sugestao", "resposta": "A segunda via custa R$ 20,00.",
                     "fontes": [{"id": "TAR-06", "titulo": "Segunda via"}], "aviso": None,
                     "dado_pessoal_mascarado": False}


def test_sugestao_reprovada_nao_devolve_o_texto():
    mentira = Mentira(**{"v5-sugerir": {"encontrou": True, "resposta": "Custa R$ 999,00.", "ids_citados": ["TAR-06"]}})
    resposta = mentira.cliente().post("/sugerir", json={"mensagem": "quanto?"}, headers=ATENDIMENTO)
    assert resposta.json()["situacao"] == "nao_usar" and resposta.json()["resposta"] is None
    assert "Custa" not in resposta.text


def test_nao_encontrei():
    mentira = Mentira(**{"v5-sugerir": {"encontrou": False, "resposta": "não encontrei", "ids_citados": []}})
    corpo = mentira.cliente().post("/sugerir", json={"mensagem": "vendem carro?"}, headers=ATENDIMENTO).json()
    assert corpo["situacao"] == "nao_encontrei" and "supervisão" in corpo["aviso"]


def test_classificar():
    corpo = Mentira().cliente().post("/classificar", json={"mensagem": "perdi"}, headers=ATENDIMENTO).json()
    assert corpo == {**RESPOSTAS["v5-classificar"], "dado_pessoal_mascarado": False}


def test_classificacao_fora_do_formato_vira_aviso():
    mentira = Mentira(**{"v5-classificar": "não sei"})
    assert mentira.cliente().post("/classificar", json={"mensagem": "x"}, headers=ATENDIMENTO).status_code == 503


@pytest.mark.parametrize("rota", ["/sugerir", "/classificar"])
def test_o_dado_pessoal_nao_chega_a_busca_nem_ao_modelo(rota):
    mentira = Mentira()
    mensagem = "Meu CPF é 123.456.789-00 e a senha é 4829. Quanto custa a segunda via?"
    corpo = mentira.cliente().post(rota, json={"mensagem": mensagem}, headers=ATENDIMENTO).json()
    enviado = " ".join(mentira.prompts + mentira.buscas)
    assert "123.456" not in enviado and "4829" not in enviado and "[CPF]" in enviado
    assert corpo["dado_pessoal_mascarado"] is True


def test_o_prompt_e_identico_ao_da_v4_em_todo_o_gabarito():
    """É o que permite usar as notas publicadas: a API não muda o que o modelo recebe."""
    mentira = Mentira()
    cliente = mentira.cliente()
    v3 = [p["mensagem"] for p in json.loads((DADOS / "v3" / "gabarito_v3.json").read_text(encoding="utf-8"))]
    with open(DADOS / "v1" / "gabarito.csv", encoding="utf-8") as arquivo:
        v1 = [linha["texto"] for linha in csv.DictReader(arquivo)]
    for texto in v3:
        cliente.post("/sugerir", json={"mensagem": texto}, headers=ATENDIMENTO)
    for texto in v1:
        cliente.post("/classificar", json={"mensagem": texto}, headers=ATENDIMENTO)
    assert mentira.prompts == ([montar_prompt_v3_defendido(t, TRECHOS) for t in v3]
                               + [montar_prompt_v1_defendido(t) for t in v1])


# ------------------------------------------------------------------------------
# /perguntar
# ------------------------------------------------------------------------------
def test_perguntar_e_continuar_a_conversa():
    mentira = Mentira()
    cliente = mentira.cliente()
    primeira = cliente.post("/perguntar", json={"pergunta": "quantos tickets?"}, headers=GESTAO).json()
    assert primeira["resposta"] == "São 200 tickets." and primeira["consulta"] == "SELECT COUNT(*) FROM tickets"
    cliente.post("/perguntar", json={"pergunta": "e de pix?", "conversa": primeira["conversa"]}, headers=GESTAO)
    assert "quantos tickets?" in mentira.prompts[2]


def test_conversa_inventada_nao_e_aceita():
    mentira = Mentira()
    resposta = mentira.cliente().post("/perguntar", json={"pergunta": "oi", "conversa": "123"}, headers=GESTAO)
    assert resposta.status_code == 404 and mentira.nada_foi_chamado()
