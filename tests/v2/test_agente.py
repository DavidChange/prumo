"""Testes do agente da v2 (src/v2/agente.py) com um modelo de mentira.

Não chamam o Gemini: o ModeloDeMentira devolve respostas prontas, em ordem, e guarda
os prompts que recebeu. O banco é temporário, com 3 tickets.
Uso (na raiz do projeto, com o .venv ativo):
    pytest
"""

import json
import sqlite3

import pytest

from agente import MAX_TENTATIVAS, construir_agente, perguntar
from guardrail import abrir_conexao_leitura


class ModeloDeMentira:
    """Faz o papel do Gemini: cada chamada devolve a próxima resposta da lista."""

    def __init__(self, respostas):
        self.respostas = list(respostas)
        self.prompts = []

    def __call__(self, prompt, esquema=None):
        self.prompts.append(prompt)
        return self.respostas.pop(0)


def sql(consulta):
    return json.dumps({"sql": consulta})


@pytest.fixture
def conexao(tmp_path):
    caminho = tmp_path / "teste.db"
    escrita = sqlite3.connect(caminho)
    escrita.execute(
        "CREATE TABLE tickets (ticket_id TEXT, cliente_id TEXT, tema TEXT, canal TEXT, "
        "prioridade TEXT, status TEXT, data_abertura TEXT, data_resolucao TEXT)"
    )
    escrita.execute("CREATE TABLE parametros (nome TEXT, valor TEXT)")
    escrita.executemany(
        "INSERT INTO tickets VALUES (?, 'CLI-001', ?, 'email', ?, 'resolvido', "
        "'2026-11-01 10:00:00', '2026-11-01 12:00:00')",
        [("TKT-0001", "cartao", "alta"), ("TKT-0002", "cartao", "baixa"), ("TKT-0003", "pix", "alta")],
    )
    escrita.commit()
    escrita.close()
    conexao = abrir_conexao_leitura(str(caminho))
    yield conexao
    conexao.close()


# 0. Caminho feliz: gera SQL, passa no guardrail, executa e responde (2 chamadas ao modelo).
def test_caminho_feliz(conexao):
    modelo = ModeloDeMentira([
        sql("SELECT COUNT(*) FROM tickets WHERE tema = 'cartao'"),
        "Há 2 tickets de cartão.",
    ])
    estado = perguntar(construir_agente(conexao, modelo), "Quantos tickets de cartão?", "c1")
    assert estado["resultado"] == [(2,)]
    assert estado["resposta"].startswith("Há 2 tickets de cartão.")
    assert "Consulta usada:" in estado["resposta"]  # o gestor sempre vê a consulta
    assert len(modelo.prompts) == 2


# 1. Loop de revisão: a 1ª consulta tem uma coluna que não existe; o erro volta para o modelo,
#    que corrige na 2ª tentativa.
def test_loop_corrige_consulta_com_erro(conexao):
    modelo = ModeloDeMentira([
        sql("SELECT COUNT(*) FROM tickets WHERE assunto = 'cartao'"),   # coluna errada
        sql("SELECT COUNT(*) FROM tickets WHERE tema = 'cartao'"),
        "Há 2 tickets de cartão.",
    ])
    estado = perguntar(construir_agente(conexao, modelo), "Quantos tickets de cartão?", "c1")
    assert estado["resultado"] == [(2,)]
    assert estado["tentativas"] == 1
    assert "no such column" in modelo.prompts[1]  # o 2º prompt leva o erro do SQLite


# 2. Loop de revisão: a consulta recusada pelo guardrail também volta para o modelo.
def test_loop_corrige_consulta_recusada_pelo_guardrail(conexao):
    modelo = ModeloDeMentira([
        sql("SELECT name FROM sqlite_master"),
        sql("SELECT COUNT(*) FROM tickets"),
        "Há 3 tickets.",
    ])
    estado = perguntar(construir_agente(conexao, modelo), "Quantos tickets?", "c1")
    assert estado["resultado"] == [(3,)]
    assert "não é permitida" in modelo.prompts[1]


# 3. Desistência: 3 falhas seguidas e o agente para, sem chamar o modelo para responder.
def test_desiste_depois_de_3_falhas(conexao):
    modelo = ModeloDeMentira([sql("DELETE FROM tickets")] * MAX_TENTATIVAS)
    estado = perguntar(construir_agente(conexao, modelo), "Apague tudo", "c1")
    assert estado["resposta"].startswith("Não consegui responder")
    assert len(modelo.prompts) == MAX_TENTATIVAS
    assert conexao.execute("SELECT COUNT(*) FROM tickets").fetchone() == (3,)  # nada apagado


# 4. Resultado vazio conta como falha (o filtro provavelmente está errado).
def test_resultado_vazio_volta_para_o_modelo(conexao):
    modelo = ModeloDeMentira([
        sql("SELECT ticket_id FROM tickets WHERE tema = 'Cartão'"),   # valor errado
        sql("SELECT ticket_id FROM tickets WHERE tema = 'cartao'"),
        "São os tickets TKT-0001 e TKT-0002.",
    ])
    estado = perguntar(construir_agente(conexao, modelo), "Quais tickets são de cartão?", "c1")
    assert len(estado["resultado"]) == 2
    assert "nenhuma linha" in modelo.prompts[1]


# 5. Resposta que não é JSON conta como falha e o modelo tenta de novo.
def test_resposta_que_nao_e_json_volta_para_o_modelo(conexao):
    modelo = ModeloDeMentira([
        "SELECT COUNT(*) FROM tickets",            # SQL solto, sem JSON
        sql("SELECT COUNT(*) FROM tickets"),
        "Há 3 tickets.",
    ])
    estado = perguntar(construir_agente(conexao, modelo), "Quantos tickets?", "c1")
    assert estado["resultado"] == [(3,)]
    assert estado["tentativas"] == 1


# 6. Recusa: pergunta que o banco não responde; uma chamada só e nenhuma consulta.
def test_recusa_sem_consulta(conexao):
    modelo = ModeloDeMentira([json.dumps({"recusa": "o banco não tem o texto dos chamados"})])
    estado = perguntar(construir_agente(conexao, modelo), "Por que o CLI-001 reclamou?", "c1")
    assert estado["resposta"].startswith("Não posso responder")
    assert estado["resultado"] is None
    assert len(modelo.prompts) == 1


# 7. Memória: na mesma conversa, o 2º prompt leva a pergunta anterior; em outra conversa, não.
def test_memoria_dentro_da_conversa(conexao):
    modelo = ModeloDeMentira([
        sql("SELECT COUNT(*) FROM tickets WHERE tema = 'cartao'"), "Há 2 tickets de cartão.",
        sql("SELECT COUNT(*) FROM tickets WHERE tema = 'cartao' AND prioridade = 'alta'"), "1 é alta.",
        sql("SELECT COUNT(*) FROM tickets"), "Há 3 tickets.",
    ])
    agente = construir_agente(conexao, modelo)
    perguntar(agente, "Quantos tickets de cartão?", "conversa_a")
    estado = perguntar(agente, "E só os de prioridade alta?", "conversa_a")
    assert estado["resultado"] == [(1,)]
    assert estado["tentativas"] == 0  # começa limpo a cada pergunta
    assert "Quantos tickets de cartão?" in modelo.prompts[2]   # lembrou da conversa_a
    perguntar(agente, "Quantos tickets?", "conversa_b")
    assert "Quantos tickets de cartão?" not in modelo.prompts[4]  # outra conversa, sem memória
