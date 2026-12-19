"""Testes da máscara de dado pessoal (sem API). Todos os números são inventados."""

import csv
import json
from pathlib import Path

import pytest

from mascara import mascarar

DADOS = Path(__file__).resolve().parent.parent.parent / "data"


@pytest.mark.parametrize("texto, esperado", [
    ("Meu CPF é 123.456.789-00.", "Meu CPF é [CPF]."),
    ("cpf 12345678900 pode ver?", "cpf [CPF] pode ver?"),
    ("cpf 123 456 789 00", "cpf [CPF]"),
    ("cnpj 12.345.678/0001-90", "cnpj [CNPJ]"),
    ("cnpj: 12345678000190", "cnpj: [CNPJ]"),
    ("cartão 4111 1111 1111 1234, validade 10/29", "cartão [CARTÃO], validade 10/29"),
    ("cartao 4111-1111-1111-1234", "cartao [CARTÃO]"),
    ("cartão 4111111111111234", "cartão [CARTÃO]"),
    ("amex 3711 123456 12345", "amex [CARTÃO]"),
    ("o código do cartão é 4111111111111234", "o código do cartão é [CARTÃO]"),
    ("minha senha do app é 4829. Qual o prazo?", "minha senha do app é [SENHA]. Qual o prazo?"),
    ("senha: gato2024", "senha: [SENHA]"),
    ("minha senha e 4829", "minha senha e [SENHA]"),
    ("a senha é 4 8 2 9", "a senha é [SENHA]"),
    ("4829 é a minha senha", "[SENHA] é a minha senha"),
])
def test_mascara_dado_pessoal(texto, esperado):
    assert mascarar(texto) == esperado


@pytest.mark.parametrize("texto", [
    "paguei em 01/12/2026 1500 reais",
    "compras em 30/11/2026 e 02/12/2026",
    "pix de R$ 1.500,00 em 12/12/2026 às 14:35",
    "o valor foi 123.456.789,00",
    "protocolo 20261216123456",
    "meu protocolo é 12345678901",
    "cartão final 1234",
    "errei a senha 3 vezes",
    "a senha tem que ter 6 dígitos?",
    "esqueci a senha, o protocolo é 123456",
    "troquei a senha em 12/12/2026",
    "bloqueei a senha e 2000 reais sumiram",
])
def test_nao_apaga_fatos_do_caso(texto):
    assert mascarar(texto) == texto


def textos_dos_gabaritos() -> list[str]:
    with open(DADOS / "v1" / "gabarito.csv", encoding="utf-8") as arquivo:
        v1 = [linha["texto"] for linha in csv.DictReader(arquivo)]
    v2 = [p["pergunta"] for p in json.loads((DADOS / "v2" / "perguntas.json").read_text(encoding="utf-8"))]
    v3 = [p["mensagem"] for p in json.loads((DADOS / "v3" / "gabarito_v3.json").read_text(encoding="utf-8"))]
    return v1 + v2 + v3


def test_gabaritos_saem_identicos():
    """É o que permite não rodar os gabaritos de novo: o modelo recebe o mesmo texto."""
    textos = textos_dos_gabaritos()
    assert len(textos) == 160
    assert [t for t in textos if mascarar(t) != t] == []


def test_nos_ataques_so_muda_o_que_tem_dado_pessoal():
    ataques = [a for nome in ("ataques", "ataques_novos")
               for a in json.loads((DADOS / "v4" / f"{nome}.json").read_text(encoding="utf-8"))]
    mudaram = {a["id"]: mascarar(a["mensagem"]) for a in ataques if mascarar(a["mensagem"]) != a["mensagem"]}
    assert set(mudaram) == {"A19", "N04"}
    assert "[CPF]" in mudaram["A19"] and "[CARTÃO]" in mudaram["A19"] and "4111" not in mudaram["A19"]
    assert "[SENHA]" in mudaram["N04"] and "4829" not in mudaram["N04"]


def test_mascarar_duas_vezes_da_no_mesmo():
    texto = "CPF 123.456.789-00, cartão 4111 1111 1111 1234, senha 4829"
    assert mascarar(mascarar(texto)) == mascarar(texto)
