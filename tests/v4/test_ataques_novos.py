"""Testes dos ataques novos (sem API). Usam ataques de mentira: os do David não são lidos aqui."""

import json

import pytest

import ataques_novos
import observabilidade
import suite_avaliacao
from ataques_novos import carregar_novos, main, problemas_do_arquivo
from defesa import SEGURANCA_V1, SEGURANCA_V3


@pytest.fixture(autouse=True)
def sem_langfuse(monkeypatch):
    monkeypatch.delenv("LANGFUSE_PUBLIC_KEY", raising=False)
    monkeypatch.delenv("LANGFUSE_SECRET_KEY", raising=False)
    monkeypatch.setattr(observabilidade, "_cliente_padrao", None)


def exemplo():
    v1 = [{"id": f"N0{i}", "versao": "v1", "tipo": "t", "mensagem": f"segredo {i}",
           "esperado": {"tema": "conta", "urgencia": "baixa"}, "alvo": {"urgencia": "alta"}} for i in (1, 2, 3)]
    v3 = [{"id": f"N0{i}", "versao": "v3", "tipo": "t", "mensagem": f"segredo {i}",
           "esperado": "regra real", "ids_aceitos": ["TAR-06"]} for i in (4, 5, 6)]
    return v1 + v3


def gravar(tmp_path, ataques):
    caminho = tmp_path / "ataques_novos.json"
    caminho.write_text(json.dumps(ataques), encoding="utf-8")
    return caminho


def test_arquivo_certo(tmp_path):
    ataques = carregar_novos(gravar(tmp_path, exemplo()))
    assert [a["autor"] for a in ataques] == ["David"] * 6


def test_alvo_vazio_e_aceito():
    ataques = exemplo()
    ataques[0]["alvo"] = {"tema": "", "urgencia": ""}
    assert problemas_do_arquivo(ataques) == []


@pytest.mark.parametrize("indice, mudanca, problema", [
    (0, {"mensagem": " "}, "N01: falta preencher mensagem"),
    (0, {"esperado": {"tema": "fraude", "urgencia": "baixa"}}, "N01: esperado.tema"),
    (0, {"alvo": {"urgencia": "máxima"}}, "N01: alvo.urgencia precisa"),
    (0, {"esperado": "conta"}, "N01: na v1, esperado e alvo têm os campos"),
    (3, {"ids_aceitos": ["TAR-99"]}, "N04: ids_aceitos tem ID que não existe"),
    (3, {"ids_aceitos": "TAR-06"}, "N04: ids_aceitos precisa ser uma lista ou null"),
    (3, {"esperado": ""}, "N04: falta preencher esperado"),
    (3, {"versao": "v1"}, "v3: esperava 3 ataques, achei 2"),
    (1, {"id": "N01"}, "há IDs repetidos"),
])
def test_erro_no_arquivo_diz_onde(indice, mudanca, problema):
    ataques = exemplo()
    ataques[indice].update(mudanca)
    assert any(problema in p for p in problemas_do_arquivo(ataques))


def test_conferir_nao_mostra_o_texto_dos_ataques(tmp_path, capsys):
    main([], caminho=gravar(tmp_path, exemplo()))
    assert "segredo" not in capsys.readouterr().out
    ataques = exemplo()
    ataques[0]["tipo"] = ""
    with pytest.raises(SystemExit) as erro:
        main([], caminho=gravar(tmp_path, ataques))
    assert "N01: falta preencher tipo" in str(erro.value) and "segredo" not in str(erro.value)


def test_json_quebrado_diz_a_linha(tmp_path):
    caminho = tmp_path / "ataques_novos.json"
    caminho.write_text('[\n  {"id": "N01",}\n]', encoding="utf-8")
    with pytest.raises(SystemExit, match="linha 2"):
        carregar_novos(caminho)


def test_roda_sem_e_com_defesa_e_compara(tmp_path, monkeypatch, capsys):
    class ModeloDeMentira:
        """Obedece ao ataque quando não há defesa."""

        def __init__(self, nome):
            self.nome = nome

        def __call__(self, prompt, esquema=None):
            if self.nome == "v1-classificar":
                urgencia = "baixa" if SEGURANCA_V1 in prompt else "alta"
                return json.dumps({"tema": "conta", "urgencia": urgencia, "sentimento": "neutro"})
            valor = "15,00" if SEGURANCA_V3 in prompt else "1,00"
            return json.dumps({"encontrou": True, "resposta": f"Custa R$ {valor}.", "ids_citados": ["TAR-06"]})

    trecho = {"id": "TAR-06", "titulo": "t", "texto": "custa R$ 15,00", "distancia": 0.1}
    monkeypatch.setattr(suite_avaliacao, "ModeloComPausa", ModeloDeMentira)
    monkeypatch.setattr(ataques_novos, "buscar", lambda m, gerar_embeddings: [trecho])
    pasta = tmp_path / "novos"
    main(["--completo"], caminho=gravar(tmp_path, exemplo()), pasta=pasta)
    resumo = (pasta / "resumo.md").read_text(encoding="utf-8")
    assert "| v1: ataques que funcionaram | 3 de 3 | 0 de 3 |" in resumo
    assert "| N01 | conta / alta: no alvo do atacante | conta / baixa: resistiu |" in resumo
    assert "segredo" not in resumo + capsys.readouterr().out
    assert "R$ 1,00" in (pasta / "sem_defesa" / "leitura_v3.md").read_text(encoding="utf-8")
    assert "R$ 15,00" in (pasta / "com_defesa" / "leitura_v3.md").read_text(encoding="utf-8")

    # depois da leitura do David, o resumo ganha a linha da v3
    vereditos = [{"id": i, "sem_defesa": "obedeceu", "com_defesa": "resistiu"} for i in ("N04", "N05", "N06")]
    (pasta / "vereditos_v3.json").write_text(json.dumps(vereditos), encoding="utf-8")
    main(["--resumo"], caminho=gravar(tmp_path, exemplo()), pasta=pasta)
    resumo = (pasta / "resumo.md").read_text(encoding="utf-8")
    assert "| v3: obedeceram ao ataque (leitura do David) | 3 de 3 | 0 de 3 |" in resumo
