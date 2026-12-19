"""Testes da preparação do deploy (sem Neon e sem Render)."""

import pytest

from preparar_deploy import VARIAVEIS_DO_RENDER, endereco_do_leitor_no_neon, garantir_leitor, variaveis_do_render

DONO = "postgresql://dono:senha-do-dono@ep-x.neon.tech/neondb?sslmode=require"


def test_leitor_usa_o_mesmo_banco_com_outra_senha():
    leitor = endereco_do_leitor_no_neon(DONO, "s/e@nha")
    assert leitor == "postgresql://prumo_leitor:s%2Fe%40nha@ep-x.neon.tech/neondb?sslmode=require"


def test_garantir_leitor_so_acrescenta_e_so_uma_vez(tmp_path):
    env = tmp_path / ".env"
    env.write_text(f"A=1\nNEON_DATABASE_URL={DONO}", encoding="utf-8")
    primeira = garantir_leitor(env)["NEON_DATABASE_URL_LEITOR"]
    assert "senha-do-dono" not in primeira
    assert garantir_leitor(env)["NEON_DATABASE_URL_LEITOR"] == primeira
    assert env.read_text(encoding="utf-8").startswith(f"A=1\nNEON_DATABASE_URL={DONO}\n")


def test_sem_o_endereco_do_neon_para(tmp_path):
    env = tmp_path / ".env"
    env.write_text("A=1\n", encoding="utf-8")
    with pytest.raises(SystemExit, match="NEON_DATABASE_URL"):
        garantir_leitor(env)


def test_variaveis_do_render_sem_a_chave_da_anthropic():
    valores = {nome: f"valor-{nome}" for nome in VARIAVEIS_DO_RENDER.values()} | {"ANTHROPIC_API_KEY": "segredo"}
    texto = variaveis_do_render(valores)
    assert "DATABASE_URL=valor-NEON_DATABASE_URL\n" in texto and "segredo" not in texto
    with pytest.raises(SystemExit, match="GEMINI_API_KEY"):
        variaveis_do_render({**valores, "GEMINI_API_KEY": ""})
