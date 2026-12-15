# v3 — Estimativa de valor (Vereda)

> **Aviso:** a Vereda é fictícia. Os números deste documento são de três tipos: **D** = estimativa do David a partir de 3 anos de atendimento bancário (não é medição); **H** = hipótese proposta pelo Claude; **M** = medido na avaliação da v3 com 30 perguntas. O objetivo é mostrar como o valor seria calculado e o que precisaria ser medido numa implantação real.

## 1. O que a v3 muda na rotina

**Hoje (antes do Prumo):** o cliente pergunta uma regra (prazo de contestação, tarifa, regra do cartão). Se o atendente não sabe de cabeça, para o atendimento, procura no normativo ou na intranet, ou pergunta a um colega. O cliente espera. Se o atendente responde de memória, pode trocar regras parecidas (débito e crédito, nacional e internacional).

**Com a v3:** o atendente cola a mensagem do cliente no copiloto e recebe uma sugestão de resposta com o ID da regra usada. Ele confere o número e a condição contra o trecho citado e envia. Quando o copiloto diz "não encontrei" ou marca a citação como inválida, o atendente pesquisa como hoje.

O copiloto não envia nada ao cliente: quem responde continua sendo o atendente.

## 2. Premissas

| # | Premissa | Valor usado | Tipo |
|---|---|---|---|
| D1 | Tempo para achar uma regra que o atendente não sabe de cabeça (abrir normativo ou intranet, achar o ponto certo ou confirmar com alguém) | 5 a 15 minutos | Estimativa do David |
| D2 | Perguntas por atendente por dia que exigem essa pesquisa | 2 a 3 (de 1 a 5) | Estimativa do David |
| H1 | Tempo para conferir a sugestão contra o trecho citado | 1 a 2 minutos | Hipótese |
| H2 | Parte das perguntas reais em que o copiloto não ajuda ("não encontrei", citação inválida ou resposta errada) e o atendente pesquisa como hoje | 15% a 30% | Hipótese |
| H3 | Custo de uma hora do atendente para a empresa (com encargos) | R$ 25 a R$ 50 | Hipótese (piso de central de chat mais júnior; teto de analista de relacionamento de fintech) |
| H4 | Dias úteis por ano | 240 | Hipótese |
| H5 | Atendentes usando o copiloto | 10, 30 ou 100 (cenários) | Hipótese |
| H6 | Manutenção (atualizar a base quando uma política muda, reindexar, rodar a avaliação de novo, acompanhar o provedor) | 6 horas por mês, a R$ 80 por hora | Hipótese |
| H7 | Tokens por resposta (instruções + 3 trechos + mensagem, e a resposta) | cerca de 600 de entrada e 100 de saída | Hipótese (a medir) |
| M1 | Respostas certas e utilizáveis nas perguntas do David | 22 de 24 | Medido |
| M2 | Chamadas por pergunta | 2 (1 embedding e 1 resposta) | Medido |

**Por que H2 não é 8%, se a avaliação deu 22 de 24:** as perguntas foram escritas por quem leu as políticas, e a base tem 40 regras curtas e limpas (limitações 1 e 5 de `resultados_avaliacao.md`). Pergunta de cliente real e normativo real são mais difíceis. O acerto real é desconhecido até a Fase 0 do plano de implantação.

## 3. Cálculo por pergunta

**Tempo do atendente com o copiloto** = (1 − H2) × H1 + H2 × D1

- Cenário baixo (D1 = 5 min, H1 = 2 min, H2 = 30%): 0,7 × 2 + 0,3 × 5 = **2,9 minutos**
- Cenário alto (D1 = 15 min, H1 = 1 min, H2 = 15%): 0,85 × 1 + 0,15 × 15 = **3,1 minutos**

**Tempo liberado por pergunta** = D1 − tempo com o copiloto

- Cenário baixo: 5 − 2,9 = **2,1 minutos**
- Cenário alto: 15 − 3,1 = **11,9 minutos**

**Por atendente, por ano:**

- Cenário baixo: 2 perguntas × 240 dias × 2,1 min = 1.008 min = **16,8 horas**, a R$ 25 = **R$ 420**
- Cenário alto: 3 perguntas × 240 dias × 11,9 min = 8.568 min = **142,8 horas**, a R$ 50 = **R$ 7.140**

**Custo de API a cada 1.000 perguntas** (nível pago do Gemini 3.1 Flash-Lite, US$ 0,25 por 1M tokens de entrada e US$ 1,50 por 1M de saída, preços de 10/12/2026; embeddings a US$ 0,20 por 1M, conferido em 14/12/2026): 0,6M × 0,25 + 0,1M × 1,50 + embeddings (menos de US$ 0,01) = **cerca de US$ 0,30**. É desprezível perto do tempo do atendente.

## 4. O valor depende do número de atendentes

| Atendentes | Valor bruto por ano | Leitura |
|---|---|---|
| 10 | R$ 4.200 a R$ 71.400 | No cenário baixo, não paga a manutenção (R$ 5.760 por ano) |
| 30 | R$ 12.600 a R$ 214.200 | Compensa |
| 100 | R$ 42.000 a R$ 714.000 | Compensa com folga |

Cálculo de cada linha: atendentes × valor por atendente (R$ 420 no cenário baixo, R$ 7.140 no alto). Custo fixo por ano: manutenção de **R$ 5.760** (H6); API de menos de US$ 50 mesmo com 100 atendentes.

**Ponto de equilíbrio:** no cenário baixo, a v3 se paga a partir de cerca de **14 atendentes**; no cenário alto, com 1.

**O cenário baixo é sensível a H1.** Se conferir a sugestão levar 4 minutos em vez de 2, o tempo liberado no cenário baixo cai de 2,1 para 0,7 minuto; com 5 minutos, cai a zero. O copiloto só vale se a conferência for rápida. Por isso a resposta mostra o ID da regra e o treinamento ensina a conferir em segundos.

## 5. Ganhos que não entram na conta

- **Cliente esperando menos:** os 5 a 15 minutos de pesquisa são, em boa parte, tempo do cliente parado no chat ou no telefone. Isso afeta o tempo médio de atendimento e a satisfação, e não está no cálculo.
- **Menos respostas de memória:** o atendente que hoje responde sem pesquisar (para não deixar o cliente esperando) passa a ter a regra na tela. Não foi medido quanto isso reduz erros.
- **Rastreabilidade:** cada resposta fica ligada a uma regra com ID. Numa reclamação ou ouvidoria, dá para mostrar qual regra foi usada.
- **Atendente novo:** quem está começando ganha mais, porque sabe menos regras de cabeça (D2 tende a ser maior).

## 6. Como validar numa implantação real

1. Medir por 2 semanas, com uma amostra de atendentes, quantas perguntas por dia exigem pesquisa e quanto tempo cada uma leva (substitui D1 e D2).
2. Medir o tempo de conferência durante o piloto (substitui H1).
3. Medir o acerto em perguntas reais de clientes, com a resposta certa definida pela supervisão (substitui H2).
4. Pedir o custo real da hora do atendente ao financeiro (substitui H3).
5. Medir os tokens reais por resposta na primeira semana (substitui H7).

## 7. Leitura honesta

- O valor é **tempo liberado do atendente**, não corte de pessoas. Vira dinheiro se reduzir fila, tempo de atendimento ou necessidade de contratação.
- **O custo de um erro não entra na conta e pode apagar o ganho.** Uma regra errada enviada ao cliente vira estorno, reclamação, ouvidoria ou problema regulatório. A P13 da avaliação mostra o tipo de erro mais difícil: valor certo, condição trocada. Por isso o atendente confere número **e condição** antes de enviar.
- O custo de implantação também não entra: transformar normativos reais em regras curtas e citáveis, com dono e vigência, é o maior trabalho do projeto (plano de implantação, seção 3).
- D1 e D2 vêm da experiência de uma pessoa, e H2 é a mais incerta. Nada aqui deve ser apresentado como número real antes das medições da seção 6.
