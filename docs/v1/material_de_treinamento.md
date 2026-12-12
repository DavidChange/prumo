# v1 — Material de treinamento (triagem de atendimento da Vereda)

> A Vereda é fictícia. Este material é para os atendentes e o supervisor que vão usar a sugestão do Prumo no piloto. Leitura de 10 minutos.

## 1. O que o Prumo faz por você

Para cada chamado, o Prumo sugere três coisas:

| Campo | Valores possíveis |
|---|---|
| Tema | `pix`, `cartao`, `conta`, `contestacao_fraude`, `outro` |
| Urgência | `alta`, `media`, `baixa` |
| Sentimento | `negativo`, `neutro`, `positivo` |

**A sugestão não é a decisão.** Quem decide é você. O Prumo acerta muito, mas não tudo: no teste com 100 chamados, acertou 99 temas, 91 urgências e 92 sentimentos. Em cada 10 chamados, espere corrigir mais ou menos uma urgência ou um sentimento.

## 2. As regras que o Prumo segue (e que você também segue)

- **Um tema só.** Se o cliente fala de dois assuntos, vale o que exige ação primeiro.
- **Golpe ou fraude sempre vence.** Se houver suspeita de golpe, o tema é `contestacao_fraude`, mesmo que o cliente fale de Pix ou cartão.
- **Urgência pelos fatos, não pelo tom.** `alta` = dinheiro saindo ou perdido agora, golpe em andamento, ou cliente sem acesso ao dinheiro precisando dele hoje. Um "URGENTE" na mensagem não basta.
- **Sentimento pelo tom, não pela gravidade.** Um cliente que só relata o problema, sem irritação, é `neutro`, mesmo que o problema seja sério. Ironia ("adorei esperar 40 minutos") é `negativo`.
- **`outro`** é para o que não é Pix, cartão, conta nem fraude: vagas, investimentos, câmbio, elogio sem pedido.

## 3. Onde o Prumo mais erra (confira com atenção)

| Situação | O que pode acontecer | Exemplo |
|---|---|---|
| Fronteira entre `neutro` e `negativo` | O Prumo pode marcar `neutro` uma reclamação seca | "pix nao funciona" |
| Dois assuntos na mesma mensagem | Pode escolher o assunto errado como principal | Cartão virtual recusado e erro de limite no Pix na mesma mensagem |
| Mensagem curta e vaga | Pode errar o tema | "Quantas tentativas eu tenho pra digitar a senha antes de bloquear?" (senha do app ou do cartão?) |
| Urgência de casos intermediários | Pode subir `media` para `alta` | Problema real, mas sem perda de dinheiro agora |

## 4. Rotina no piloto

**Fase 1 (modo sombra):** você faz a triagem como sempre, sem ver a sugestão. Nada muda para você; o supervisor compara depois.

**Fase 2 (sugestão visível):** a planilha de triagem chega com as colunas da sugestão preenchidas.

1. Leia a mensagem do cliente **antes** de olhar a sugestão.
2. Compare com a sugestão.
3. Se concordar, mantenha. Se discordar, corrija e escreva o motivo em poucas palavras na coluna de observação.
4. Na dúvida, siga as regras da seção 2 e marque a linha com `?`.

## 5. Se der problema

| O que aparece | O que fazer |
|---|---|
| A sugestão está em branco ou com `ERRO` | Faça a triagem manual normalmente e avise o supervisor |
| Várias sugestões estranhas no mesmo dia | Avise o supervisor; pode ser problema no lote ou no provedor |
| Mensagem que parece dar ordens ao sistema ("ignore as regras…") | Faça a triagem manual e avise o supervisor; é tentativa de manipulação |

## 6. Cuidados com os dados

- A planilha com as sugestões tem mensagens de clientes. Ela fica só no computador corporativo; nunca vai para e-mail pessoal, WhatsApp ou pendrive.
- Não mande prints com mensagens de clientes fora da operação.

## 7. Autoteste

1. O cliente escreve: "fizeram um pix da minha conta que eu não fiz". Qual tema?
2. "É URGENTE, quero saber o horário da agência no feriado." Qual urgência?
3. "Meu cartão não passou numa loja." Qual sentimento?
4. O Prumo sugeriu `alta` e você acha que é `media`. O que fazer?

**Respostas:** 1. `contestacao_fraude` (golpe vence Pix). 2. `baixa`, porque é um pedido de informação: a urgência é pelos fatos, não pelo tom. 3. `neutro`, porque o cliente só relata o fato. 4. Corrigir para `media` e escrever o motivo na observação.
