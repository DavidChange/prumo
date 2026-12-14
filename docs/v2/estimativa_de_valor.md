# v2 — Estimativa de valor (Vereda)

> **Aviso:** a Vereda é fictícia. Os números de tempo, volume e custo deste documento são **hipóteses** (marcadas com **H**), propostas pelo Claude a partir de referências gerais, e não medições de uma operação real. Os números medidos vêm da avaliação da v2 com 30 perguntas (marcados com **M**). O objetivo é mostrar como o valor seria calculado e o que precisaria ser medido numa implantação real.

## 1. O que a v2 muda na rotina

**Hoje (antes do Prumo):** quando a gestão quer um número que não está num relatório pronto ("quantos tickets de cartão chegaram por e-mail em outubro?"), pede a quem sabe SQL. Essa pessoa (aqui chamada de **analista**) para o que está fazendo, escreve a consulta, confere e responde. A gestão espera, e muitas perguntas pequenas nem chegam a ser feitas.

**Com a v2:** o gestor pergunta em português no terminal e recebe a resposta com a consulta usada e o período considerado. O analista deixa de escrever a consulta e passa a **conferir** a consulta do agente quando o número vai para uma decisão ou um relatório. Nas perguntas em que o agente recusa ou não consegue, o analista faz como hoje.

O agente não decide nada: ele busca um número. Um número errado com cara de certo é o risco principal (seção 7), por isso a conferência do analista continua no cálculo.

## 2. Premissas

| # | Premissa | Valor usado | Tipo |
|---|---|---|---|
| H1 | Tempo do analista para responder uma pergunta avulsa hoje (interromper, escrever, conferir, responder) | 20 a 40 minutos | Hipótese |
| H2 | Tempo do analista para conferir a consulta do agente | 3 a 5 minutos | Hipótese |
| H3 | Parte das perguntas reais que o agente recusa ou erra e que voltam para o analista | 15% a 30% | Hipótese |
| H4 | Custo de uma hora do analista para a empresa (com encargos) | R$ 60 a R$ 80 | Hipótese |
| H5 | Perguntas avulsas da gestão por semana | 5, 20 ou 50 (cenários) | Hipótese |
| H6 | Semanas de trabalho por ano | 48 | Hipótese |
| H7 | Manutenção (atualizar as regras do prompt quando o banco muda, rodar a avaliação de novo, acompanhar o provedor) | 4 horas por mês, a R$ 80 por hora | Hipótese |
| H8 | Tokens por chamada ao modelo (regras do banco + pergunta + histórico + resposta) | cerca de 1.000 de entrada e 150 de saída | Hipótese (a medir) |
| M1 | Acerto nas 30 perguntas de avaliação | 30 de 30 | Medido |
| M2 | Chamadas ao modelo por pergunta | 1,9 (58 chamadas em 30 perguntas) | Medido |
| M3 | Consultas fora das regras executadas no banco | 0 | Medido |

**Por que H3 não é 0%, se a avaliação deu 30 de 30:** as 30 perguntas foram escritas junto com as regras do prompt (limitação 1 de `resultados_avaliacao.md`). Pergunta real vem com sinônimos, métricas sem definição combinada e tabelas que o agente não conhece. O acerto real é desconhecido até a Fase 0 do plano de implantação.

## 3. Cálculo por pergunta

**Tempo do analista com o agente** = (1 − H3) × H2 + H3 × H1

- Cenário baixo (H1 = 20 min, H2 = 5 min, H3 = 30%): 0,7 × 5 + 0,3 × 20 = **9,5 minutos**
- Cenário alto (H1 = 40 min, H2 = 3 min, H3 = 15%): 0,85 × 3 + 0,15 × 40 = **8,6 minutos**

**Tempo liberado por pergunta** = H1 − tempo com o agente

- Cenário baixo: 20 − 9,5 = **10,5 minutos**
- Cenário alto: 40 − 8,6 = **31 minutos** (arredondado)

**Custo de API a cada 1.000 perguntas** (nível pago do Gemini 3.1 Flash-Lite, US$ 0,25 por 1M tokens de entrada e US$ 1,50 por 1M de saída, preços de 10/12/2026): 1.900 chamadas (M2) × (1.000 de entrada e 150 de saída) = 1,9M × 0,25 + 0,29M × 1,50 = **cerca de US$ 0,90**. É desprezível perto do tempo do analista.

## 4. O valor depende do volume

| Perguntas por semana | Horas liberadas por ano | Valor bruto por ano | Leitura |
|---|---|---|---|
| 5 | 42 a 124 horas | R$ 2.520 a R$ 9.920 | No cenário baixo, não paga a manutenção (R$ 3.840 por ano) |
| 20 | 168 a 496 horas | R$ 10.080 a R$ 39.680 | Compensa |
| 50 | 420 a 1.240 horas | R$ 25.200 a R$ 99.200 | Compensa com folga |

Cálculo de cada linha: perguntas por semana × 48 semanas × tempo liberado por pergunta × custo da hora (cenário baixo: 10,5 min e R$ 60; cenário alto: 31 min e R$ 80). Custos fixos por ano: manutenção de **R$ 3.840** (H7) e API de **menos de US$ 5**, mesmo com 50 perguntas por semana.

**Ponto de equilíbrio:** no cenário baixo, cada pergunta libera R$ 10,50 de tempo do analista; a v2 se paga a partir de cerca de **8 perguntas por semana**. No cenário alto, a partir de cerca de 2.

**Comparação com a v1:** a v1 só se pagava a partir de ~100 chamados por semana, porque economizava segundos por chamado. A v2 economiza minutos por pergunta, de uma pessoa mais cara, então se paga com volume bem menor. Em compensação, o erro da v2 é mais caro (seção 7).

## 5. Ganhos que não entram na conta

- **Perguntas que hoje não são feitas:** se perguntar fica barato, a gestão pergunta mais e decide com dados. É provavelmente o maior ganho, e o mais difícil de medir.
- **Resposta na hora:** o gestor não espera o analista ter tempo. O tempo de espera da gestão não entra no cálculo.
- **Menos interrupção do analista:** pedidos pequenos quebram o trabalho principal; o custo dessa quebra vai além dos minutos de cada pedido.
- **Regras escritas num lugar só:** as definições de SLA, reincidência e "esta semana" ficam no prompt e valem para todo mundo, em vez de cada pessoa calcular de um jeito.

## 6. Como validar numa implantação real

1. Contar por 4 semanas as perguntas avulsas que chegam ao analista e o tempo gasto em cada uma (substitui H1 e H5).
2. Medir o tempo de conferência da consulta do agente durante o piloto (substitui H2).
3. Medir o acerto do agente em perguntas reais da gestão, com a resposta do analista como referência (substitui H3).
4. Pedir o custo real da hora do analista ao financeiro (substitui H4).
5. Medir os tokens reais por chamada na primeira semana (substitui H8).

## 7. Leitura honesta

- O valor é **tempo liberado do analista**, não corte de pessoas. Ele vira dinheiro só se esse tempo for usado em trabalho mais importante.
- **O custo de um erro não entra na conta e pode apagar o ganho.** Um número plausível e errado que vai para uma decisão (contratar, mudar fila, cobrar um fornecedor) custa mais do que meses de tempo liberado. Por isso o plano mantém a conferência do analista para números que vão para decisões.
- O custo de implantação (adaptar as regras do prompt ao banco real, montar o conjunto de perguntas reais, o piloto) também não entra: são semanas de trabalho de implantação, pagas uma vez.
- H1, H3 e H5 decidem o resultado, e H3 é a mais incerta: o 30 de 30 da avaliação não diz quanto o agente acerta com perguntas reais. Nada aqui deve ser apresentado como número real antes das medições da seção 6.
