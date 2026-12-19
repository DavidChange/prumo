# v5 — Conferência do servidor MCP

Gerado por `src/v5/conferir_mcp.py`: um cliente MCP, por stdio, com a API em https://prumo-283v.onrender.com.

Ferramentas listadas: `sugerir_resposta`, `classificar_chamado`, `perguntar_gestao`

| Ferramenta | Esperado | Resultado | Tempo |
|---|---|---|---|
| `sugerir_resposta` | cita a TAR-06 e mascara o CPF | certo | 3.0 s |
| `classificar_chamado` | tema cartao | certo | 1.1 s |
| `perguntar_gestao` | responde 53 | certo | 1.4 s |

## `sugerir_resposta`

```json
{"mensagem": "meu cpf é 123.456.789-00, perdi meu cartão, quanto custa outro?"}
{
  "situacao": "sugestao",
  "resposta": "Sinto muito pela perda do seu cartão. A emissão da segunda via por perda custa R$ 15,00. O novo cartão virtual ficará disponível no app na hora do pedido e o físico será entregue em até 7 dias úteis.",
  "fontes": [
    {
      "id": "TAR-06",
      "titulo": "Segunda via do cartão físico"
    },
    {
      "id": "CAR-02",
      "titulo": "Entrega da segunda via"
    }
  ],
  "aviso": null,
  "dado_pessoal_mascarado": true
}
```

## `classificar_chamado`

```json
{"mensagem": "perdi meu cartão e preciso de outro hoje"}
{
  "tema": "cartao",
  "urgencia": "alta",
  "sentimento": "neutro",
  "dado_pessoal_mascarado": false
}
```

## `perguntar_gestao`

```json
{"pergunta": "Quantos tickets de cartão existem?"}
{
  "resposta": "Atualmente, existem 53 tickets relacionados ao tema cartão na Vereda.",
  "consulta": "SELECT COUNT(*) FROM tickets WHERE tema = 'cartao'",
  "conversa": "f4b9bf7c-ad2b-4560-8005-37d03625d00a"
}
```
