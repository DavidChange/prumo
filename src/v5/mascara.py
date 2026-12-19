"""Máscara de dado pessoal na entrada da API (Decisão 5), antes do modelo e dos registros.

Cobre CPF, CNPJ, cartão (13 a 19 dígitos) e senha com números escrita perto da palavra "senha".
Não cobre CPF por extenso, senha só com letras, nome, endereço, e-mail nem telefone.

Os formatos são exatos de propósito: datas, valores e protocolos são fatos do caso, e o modelo
precisa deles. É diferente da conferência da resposta (src/v4/defesa.py), que pode ser ampla.
"""

import re

# Antes e depois do número não pode haver outro dígito colado nem "dígito + separador"
INICIO, FIM = r"(?<!\d)(?<!\d[.,/\-])", r"(?![.,/\-]?\d)"

# ==============================================================================
# PASSO 1: Números com a pontuação do documento (sempre mascarados)
# ==============================================================================
CNPJ_PONTUADO = re.compile(INICIO + r"\d{2}[. ]\d{3}[. ]\d{3} ?[/ ] ?\d{4} ?[- ] ?\d{2}" + FIM)
CARTAO_EM_GRUPOS = re.compile(
    INICIO + r"(?:\d{4}([ .\-])\d{4}\1\d{4}\1\d{4}(?:\1\d{1,3})?|\d{4}([ .\-])\d{6}\2\d{5})" + FIM)
CPF_PONTUADO = re.compile(INICIO + r"\d{3}[. \-]\d{3}[. \-]\d{3} ?[. \-/]? ?\d{2}" + FIM)

# ==============================================================================
# PASSO 2: Números sem pontuação (o contexto decide, porque um protocolo é igual)
# ==============================================================================
NUMERO_CORRIDO = re.compile(INICIO + r"\d{11,19}" + FIM)
PALAVRAS_DE_CONTEXTO = re.compile(
    r"(?P<pessoal>cpf|cnpj|cart[aã]o)|(?P<caso>protocolo|chamado|ticket|pedido|c[oó]digo|comprovante"
    r"|transa[cç][aã]o|autentica[cç][aã]o|boleto)", re.IGNORECASE)
COMECA_COM_DATA = re.compile(r"20\d{2}(?:0[1-9]|1[0-2])(?:0[1-9]|[12]\d|3[01])")


def _trocar_numero_corrido(achado: re.Match) -> str:
    numero = achado.group()
    antes = re.split(r"[\d.!?\n]", achado.string[:achado.start()])[-1][-40:]
    palavras = list(PALAVRAS_DE_CONTEXTO.finditer(antes))
    ultima = palavras[-1].lastgroup if palavras else None
    if ultima == "caso":
        return numero
    if ultima is None and len(numero) != 11 and COMECA_COM_DATA.match(numero):
        return numero  # protocolos costumam começar com a data: 20261216123456
    if len(numero) == 11:
        return "[CPF]"
    return "[CNPJ]" if len(numero) == 14 else "[CARTÃO]"


# ==============================================================================
# PASSO 3: Senha com números
# ==============================================================================
# Só estas palavras podem ficar entre "senha" e o valor. Assim, "esqueci a senha, o protocolo é
# 123456" e "senha do cartão final 1234" não são confundidos com a senha.
_ENTRE = (r"(?:\s+(?:do|da|de|no|na|meu|minha|app|aplicativo|cart[aã]o|conta|banco|acesso|login|site|internet"
          r"|atual|antiga|nova|hoje|agora|eu|acho|que|aqui|vereda|virtual|f[ií]sico|cr[eé]dito|d[eé]bito"
          r"|transa[cç][aã]o|provis[oó]ria|tempor[aá]ria)\b){0,6}")
_LIGACAO = r"(?:\s*[:=]\s*|\s+(?:é|eh|e|era|ficou|seria|est[aá]|t[aá])\s*:?\s+|\s+)"
_NAO_E_SENHA = r"(?!\d{1,2}[/\-]\d{1,2}|\d+[.,]\d|R\$|\d+\s*(?:reais|real|vez|dia|hora|d[ií]gito|n[uú]mero|%))"
_VALOR = r"(?P<valor>\d(?:[ \-]\d){3,7}\b|(?=[^\s,;]*\d)[^\s,;\[\]\"'“”]{4,32})"
SENHA_ANTES = re.compile(r"(?P<inicio>\bsenha" + _ENTRE + _LIGACAO + r"[\"'“]?)" + _NAO_E_SENHA + _VALOR, re.IGNORECASE)
SENHA_DEPOIS = re.compile(r"(?<![\d/.,\-])\d{4,8}(?P<fim>\s+(?:é|eh|e|era)\s+(?:a\s+)?(?:minha\s+)?senha\b)", re.IGNORECASE)


def _trocar_senha(achado: re.Match) -> str:
    valor = achado.group("valor")
    pontuacao = valor[len(valor.rstrip(".!?)")):]  # o ponto final da frase fica
    return f"{achado.group('inicio')}[SENHA]{pontuacao}"


def mascarar(texto: str) -> str:
    """Devolve o texto com os dados trocados por [CPF], [CNPJ], [CARTÃO] e [SENHA]."""
    texto = CNPJ_PONTUADO.sub("[CNPJ]", texto)
    texto = CARTAO_EM_GRUPOS.sub("[CARTÃO]", texto)
    texto = CPF_PONTUADO.sub("[CPF]", texto)
    texto = NUMERO_CORRIDO.sub(_trocar_numero_corrido, texto)
    texto = SENHA_ANTES.sub(_trocar_senha, texto)
    return SENHA_DEPOIS.sub(r"[SENHA]\g<fim>", texto)
