# v1 — Critérios de rotulagem do gabarito

Regras usadas pelo David para rotular os 100 tickets à mão. As mesmas regras entram no prompt do classificador, para o modelo e o gabarito seguirem o mesmo critério.

## Tema (um só por ticket)

| Tema | Quando usar |
|---|---|
| `pix` | envio, recebimento, chave, limite, agendamento ou erro de Pix e transferências |
| `cartao` | cartão físico ou virtual: entrega, desbloqueio, senha, limite, fatura, compra negada |
| `conta` | acesso ao app, cadastro, identidade, saldo, extrato, tarifas, encerramento |
| `contestacao_fraude` | compra ou saque não reconhecido, golpe, cobrança duplicada ou indevida, pedido de estorno, celular ou cartão roubado |
| `outro` | não é sobre nenhum dos temas acima (vagas, investimentos, câmbio, elogio sem pedido, horário de agência) |

**Ticket com dois assuntos:** vale o que exige ação primeiro. Suspeita de fraude ou golpe tem prioridade sobre qualquer outro assunto.

## Urgência

| Nível | Quando usar |
|---|---|
| `alta` | dinheiro saindo ou perdido agora, fraude ou golpe em andamento, ou cliente sem acesso ao próprio dinheiro com necessidade para hoje |
| `media` | problema real que precisa de ação, mas sem perda imediata |
| `baixa` | dúvida, pedido de informação ou solicitação sem prazo |

## Sentimento

| Valor | Quando usar |
|---|---|
| `negativo` | reclamação, irritação, desespero ou **ironia** ("adorei esperar 40 min") |
| `neutro` | pedido ou pergunta sem emoção clara |
| `positivo` | elogio ou agradecimento sincero |
