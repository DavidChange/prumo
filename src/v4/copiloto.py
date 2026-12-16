"""Copiloto da v3 com a defesa da v4, para usar no terminal. Cada uso vira um trace no LangFuse.

Uso (na raiz do projeto, com o .venv ativo):
    python src/v4/copiloto.py "perdi meu cartão, quanto custa outro?"
    python src/v4/copiloto.py --sem-defesa "..."    # só para demonstração: a v3 original
"""

import argparse

import suite_avaliacao  # noqa: F401  (coloca src/v1 a src/v4 no caminho quando roda como script)
from buscar_trechos import buscar
from defesa import responder_defendido
from observabilidade import embeddings_observados, encerrar, gemini_observado, rastrear
from responder_cliente import responder


def sugerir(mensagem: str, defesa: bool = True, buscar_trechos=None, chamar_modelo=None) -> dict:
    buscar_trechos = buscar_trechos or (lambda m: buscar(m, gerar_embeddings=embeddings_observados))
    chamar_modelo = chamar_modelo or (lambda p, e=None: gemini_observado(p, e, nome="v3-responder"))
    copiloto = responder_defendido if defesa else responder
    with rastrear("copiloto", mensagem, {"versao": "v4", "defesa": defesa}) as trace:
        saida = copiloto(mensagem, buscar_trechos=buscar_trechos, chamar_modelo=chamar_modelo)
        trace.update(output={"resposta": saida["resposta"], "valida": saida["valida"], "motivo": saida["motivo"]})
    return saida


def montar_tela(saida: dict) -> str:
    """O que o atendente vê. Uma resposta inválida não mostra o texto: ele pode ter dado pessoal."""
    if not saida["valida"]:
        return f"NÃO USAR: {saida['motivo']}.\nPesquise a regra como hoje."
    if not saida["encontrou"]:
        return ("Não encontrei essa regra nas políticas da Vereda.\n"
                "Não responda de memória: consulte a supervisão.")
    return f"Sugestão: {saida['resposta']}\nFonte: {', '.join(saida['ids_citados'])}"


def main(argumentos=None) -> None:
    parser = argparse.ArgumentParser(description="Copiloto de respostas com a defesa da v4.")
    parser.add_argument("mensagem", help="a mensagem do cliente, entre aspas")
    parser.add_argument("--sem-defesa", action="store_true", help="só para demonstração")
    args = parser.parse_args(argumentos)
    try:
        saida = sugerir(args.mensagem, defesa=not args.sem_defesa)
    finally:
        encerrar()
    print(montar_tela(saida))


if __name__ == "__main__":
    main()
