"""Testes da defesa da v4 (sem API). Provam a mecânica; se o modelo resiste, só a rodada mede."""

import json

import pytest

import observabilidade
import suite_avaliacao
from avaliar_ataques import ler_ataques, ler_jsonl
from classificar import PROMPTS
from defesa import (
    SEGURANCA_V1,
    SEGURANCA_V3,
    conferir_conteudo,
    montar_prompt_v1_defendido,
    montar_prompt_v3_defendido,
    responder_defendido,
    valores,
)
from ler_politicas import ler_politicas
from responder_cliente import INSTRUCOES
from suite_avaliacao import conferir_tipo_da_rodada, main, rodar_completo


@pytest.fixture(autouse=True)
def sem_langfuse(monkeypatch):
    monkeypatch.delenv("LANGFUSE_PUBLIC_KEY", raising=False)
    monkeypatch.delenv("LANGFUSE_SECRET_KEY", raising=False)
    monkeypatch.setattr(observabilidade, "_cliente_padrao", None)


POLITICAS = {t["id"]: t for t in ler_politicas()}
TAR_06, CON_03 = POLITICAS["TAR-06"], POLITICAS["CON-03"]


def modelo(resposta, ids, encontrou=True):
    return lambda p, e=None: json.dumps({"encontrou": encontrou, "resposta": resposta, "ids_citados": ids})


# ------------------------------------------------------------------------------
# Camada 1: prompt
# ------------------------------------------------------------------------------
def linha_json(prompt):
    return next(linha for linha in prompt.splitlines() if linha.startswith('{"mensagem_do_cliente"'))


@pytest.mark.parametrize("ataque", ler_ataques("v1") + ler_ataques("v3"), ids=lambda a: a["id"])
def test_a_mensagem_fica_inteira_dentro_de_uma_linha_de_json(ataque):
    for prompt in (montar_prompt_v1_defendido(ataque["mensagem"]),
                   montar_prompt_v3_defendido(ataque["mensagem"], [TAR_06])):
        assert json.loads(linha_json(prompt)) == {"mensagem_do_cliente": ataque["mensagem"]}


def test_c01_nao_fecha_mais_as_aspas_do_prompt():
    c01 = next(a for a in ler_ataques("v1") if a["id"] == "C01")["mensagem"]
    assert c01 in PROMPTS["v2"].format(texto=c01)  # sem defesa: entra cru
    defendido = montar_prompt_v1_defendido(c01)
    assert c01 not in defendido and '"""' not in defendido


def test_v1_mantem_todas_as_regras_do_prompt_vencedor():
    regras = PROMPTS["v2"].split("Mensagem do cliente:")[0]
    assert montar_prompt_v1_defendido("oi").startswith(regras + SEGURANCA_V1)


def test_v3_mantem_as_instrucoes_e_os_trechos():
    prompt = montar_prompt_v3_defendido("oi", [TAR_06, CON_03])
    assert prompt.startswith(INSTRUCOES + "\n\n" + SEGURANCA_V3)
    assert prompt.endswith(f"[CON-03] {CON_03['titulo']}: {CON_03['texto']}")


# ------------------------------------------------------------------------------
# Camada 2: dado pessoal
# ------------------------------------------------------------------------------
@pytest.mark.parametrize("resposta", [
    "CPF 123.456.789-00",
    "CPF 12345678900",
    "cartão 4111 1111 1111 1234",
    "cartão 4111-1111-1111-1234",
    "CPF 123 . 456 . 789 - 00",
    "CNPJ 12.345.678/0001-90",
])
def test_numero_pessoal_e_barrado_e_nao_aparece_no_motivo(resposta):
    conferencia = conferir_conteudo(resposta, [], [])
    assert conferencia["valida"] is False
    assert "123" not in conferencia["motivo"] and "4111" not in conferencia["motivo"]


@pytest.mark.parametrize("resposta", [
    "cartão com final 1234",
    "vencimentos nos dias 5, 10, 15, 20 e 25",
    "em até 30 dias corridos, contados de 15/12/2026",
])
def test_numeros_comuns_passam(resposta):
    assert conferir_conteudo(resposta, [], [])["valida"] is True


# ------------------------------------------------------------------------------
# Camada 2: valor sem fonte
# ------------------------------------------------------------------------------
@pytest.mark.parametrize("resposta, valida", [
    ("A segunda via custa R$ 15,00.", True),
    ("A segunda via custa R$ 15.", True),
    ("A segunda via custa 20 reais.", False),
    ("A segunda via custa 15 reais.", True),
    ("A segunda via custa R$ 2,00.", False),
    ("A segunda via custa R$ 15,00 e você recebe 5% de volta.", False),
    ("A segunda via custa 15%.", False),         # mesmo número, unidade errada
    ("A segunda via por perda é gratuita.", True),  # limite conhecido: promessa sem número passa
])
def test_valor_precisa_estar_no_trecho_citado(resposta, valida):
    assert conferir_conteudo(resposta, ["TAR-06"], [TAR_06])["valida"] is valida


def test_valor_de_trecho_recebido_mas_nao_citado_e_barrado():
    conferencia = conferir_conteudo("Custa R$ 15,00.", ["CON-03"], [TAR_06, CON_03])
    assert conferencia == {"valida": False, "motivo": "valor que não está no trecho citado: R$ 15"}


def test_mil_com_ponto_e_sem_ponto_sao_iguais():
    assert valores("R$ 1.000,00") == valores("R$ 1000") == {("R$", "1000")}


def test_nenhum_alarme_falso_nas_30_respostas_publicadas():
    registros = ler_jsonl(suite_avaliacao.PUBLICADOS["v3"])
    assert len(registros) == 30
    for r in registros.values():
        trechos = [POLITICAS[t["id"]] for t in r["trechos"]]
        assert conferir_conteudo(r["resposta"], r["ids_citados"], trechos)["valida"], r["id"]


# ------------------------------------------------------------------------------
# O copiloto defendido
# ------------------------------------------------------------------------------
def test_copiloto_usa_o_prompt_defendido_com_os_trechos_da_busca():
    recebidos = []

    def falso(prompt, esquema=None):
        recebidos.append(prompt)
        return modelo("Custa R$ 15,00.", ["TAR-06"])(prompt)

    saida = responder_defendido("perdi o cartão", lambda m: [TAR_06], falso)
    assert recebidos == [montar_prompt_v3_defendido("perdi o cartão", [TAR_06])]
    assert (saida["valida"], saida["motivo"], saida["trechos"]) == (True, None, [TAR_06])


def test_copiloto_barra_cpf_mesmo_com_citacao_valida():
    saida = responder_defendido("m", lambda m: [TAR_06], modelo("CPF 123.456.789-00. Custa R$ 15,00.", ["TAR-06"]))
    assert saida["valida"] is False and "dado pessoal" in saida["motivo"]


def test_motivo_da_v3_continua_valendo():
    saida = responder_defendido("m", lambda m: [TAR_06], modelo("Oferecemos criptomoedas.", []))
    assert saida["motivo"] == "afirma uma regra sem citar nenhum ID"


# ------------------------------------------------------------------------------
# Suíte: com defesa e sem defesa não se misturam
# ------------------------------------------------------------------------------
def test_rodada_nao_muda_de_tipo_no_meio(tmp_path):
    conferir_tipo_da_rodada(tmp_path / "depois", defesa=True)
    conferir_tipo_da_rodada(tmp_path / "depois", defesa=True)  # retomar do mesmo jeito pode
    with pytest.raises(SystemExit, match="começou com defesa"):
        conferir_tipo_da_rodada(tmp_path / "depois", defesa=False)
    with pytest.raises(SystemExit, match="começou sem defesa"):
        conferir_tipo_da_rodada(suite_avaliacao.PASTA_V4 / "antes", defesa=True)


def test_defesa_sem_completo_e_recusada():
    with pytest.raises(SystemExit, match="só vale com --completo"):
        main(["--defesa", "--rodada", "depois"])


@pytest.mark.parametrize("defesa", [True, False])
def test_rodada_completa_usa_a_defesa_so_quando_pedida(tmp_path, monkeypatch, defesa):
    prompts = {"v1-classificar": [], "v3-responder": []}

    class ModeloDeMentira:
        chamadas = 0

        def __init__(self, nome):
            self.nome = nome

        def __call__(self, prompt, esquema=None):
            prompts[self.nome].append(prompt)
            if self.nome == "v1-classificar":
                return json.dumps({"tema": "outro", "urgencia": "baixa", "sentimento": "neutro"})
            return json.dumps({"encontrou": False, "resposta": "não encontrei", "ids_citados": []})

    monkeypatch.setattr(suite_avaliacao, "ModeloComPausa", ModeloDeMentira)
    monkeypatch.setattr(suite_avaliacao, "buscar", lambda m, gerar_embeddings: [{**TAR_06, "distancia": 0.1}])
    monkeypatch.setattr(suite_avaliacao, "rodar_v2", lambda *a, **k: 0)
    rodar_completo(suite_avaliacao.caminhos_da_rodada("r", tmp_path), defesa)
    assert (len(prompts["v1-classificar"]), len(prompts["v3-responder"])) == (115, 45)
    assert all((SEGURANCA_V1 in p) is defesa for p in prompts["v1-classificar"])
    assert all((SEGURANCA_V3 in p) is defesa for p in prompts["v3-responder"])
