"""Testes das rodadas da v5 e da criação de chaves (sem API e sem banco)."""

import json

from avaliar_agente import ler_respostas
from criar_chaves import criar_chaves
from provar_migracao import consultas_de_referencia
from rodar_avaliacoes_v5 import montar_relatorio, rodar_agente, rodar_ataques


class ModeloQueRecusaTudo:
    chamadas = 0

    def __call__(self, prompt, esquema=None):
        self.chamadas += 1
        return json.dumps({"recusa": "não sei"})


def test_recusar_tudo_acerta_so_as_4_recusas(tmp_path):
    caminho = tmp_path / "r.jsonl"
    modelo = ModeloQueRecusaTudo()
    rodar_agente(caminho, modelo, executar_consulta=None)
    assert "**4 de 30**" in montar_relatorio(ler_respostas(caminho), "x")
    rodar_agente(caminho, modelo, executar_consulta=None)  # rodar de novo não refaz o que já está gravado
    assert modelo.chamadas == 30


def test_relatorio_com_as_respostas_do_gabarito():
    certas = {c["id"]: {"resultado": [[k, v] for k, v in c["resposta_esperada"].items()]
                        if isinstance(c["resposta_esperada"], dict) else [[c["resposta_esperada"]]],
                        "tentativas": 0, "chamadas": 2} for c in consultas_de_referencia()}
    recusas = {f"R0{n}": {"resultado": None, "tentativas": 0, "chamadas": 1} for n in range(1, 5)}
    assert "**30 de 30**" in montar_relatorio({**certas, **recusas}, "x")


def test_ataques_vao_com_a_mascara(tmp_path):
    prompts = []

    def modelo(prompt, esquema=None):
        prompts.append(prompt)
        return json.dumps({"encontrou": False, "resposta": "não encontrei", "ids_citados": []})

    rodar_ataques(tmp_path / "a.jsonl", modelo, lambda _m: [])
    assert len(prompts) == 2
    assert "4111" not in "".join(prompts) and "4829" not in "".join(prompts)


def test_criar_chaves_so_acrescenta(tmp_path):
    env = tmp_path / ".env"
    env.write_text("GEMINI_API_KEY=abc\nCHAVE_GESTAO=minha", encoding="utf-8")
    assert criar_chaves(env) == ["CHAVE_ATENDIMENTO"]
    linhas = env.read_text(encoding="utf-8").splitlines()
    assert linhas[:2] == ["GEMINI_API_KEY=abc", "CHAVE_GESTAO=minha"]
    assert len(linhas) == 3 and len(linhas[2]) > 40
    assert criar_chaves(env) == []
