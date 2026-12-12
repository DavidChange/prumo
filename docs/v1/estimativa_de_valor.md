# v1 — Estimativa de valor (Vereda)

> **Aviso:** a Vereda é fictícia. Os números de tempo e custo deste documento são **hipóteses** (marcadas com **H**), propostas pelo Claude a partir de referências gerais de atendimento, e não medições nem experiência de uma operação real. Os números medidos vêm do gabarito de 100 tickets da v1 (marcados com **M**). O objetivo é mostrar como o valor seria calculado e o que precisaria ser medido numa implantação real.

## 1. O que a v1 muda na rotina

**Hoje (antes do Prumo):** o atendente lê cada mensagem e escolhe, à mão, tema, urgência e o tom da resposta. Quando erra, o chamado vai para a fila errada ou com a prioridade errada e precisa ser reclassificado.

**Com a v1:** o Prumo sugere tema, urgência e sentimento para cada chamado. O atendente **confere e corrige** a sugestão, em vez de decidir do zero. O atendente continua responsável pela decisão final: com 91% de acerto em urgência (**M**), não dá para deixar o modelo decidir sozinho.

## 2. Premissas

| # | Premissa | Valor usado | Tipo |
|---|---|---|---|
| H1 | Tempo de triagem manual por chamado (ler, decidir tema, urgência e tom) | 60 a 90 segundos | Hipótese |
| H2 | Tempo de triagem com a sugestão do Prumo (conferir e corrigir quando precisar) | 15 a 20 segundos | Hipótese |
| H3 | Custo de uma hora de atendente para a empresa (com encargos) | R$ 35 a R$ 45 | Hipótese |
| H4 | Semanas de trabalho por ano | 48 | Hipótese |
| H5 | Manutenção (ajustar o prompt, rodar a avaliação de novo, acompanhar o provedor) | 2 horas por mês, a R$ 80 por hora | Hipótese |
| H6 | Tokens por chamado (prompt + texto + resposta) | cerca de 600 de entrada e 60 de saída | Hipótese (a medir) |
| M1 | Acerto do prompt v2 no gabarito | tema 99%, urgência 91%, sentimento 92% | Medido (100 tickets) |
| M2 | Respostas fora do formato | 0 em 200 chamadas | Medido |

## 3. Cálculo por 1.000 chamados

**Tempo liberado por chamado** = H1 − H2

- Cenário baixo: 60 − 20 = **40 segundos**
- Cenário alto: 90 − 15 = **75 segundos**

**Horas liberadas a cada 1.000 chamados:**

- Cenário baixo: 1.000 × 40 s = **11,1 horas**
- Cenário alto: 1.000 × 75 s = **20,8 horas**

**Custo de API a cada 1.000 chamados** (nível pago do Gemini 3.1 Flash-Lite, US$ 0,25 por 1M tokens de entrada e US$ 1,50 por 1M de saída, preços de 10/12/2026): 0,6M × 0,25 + 0,06M × 1,50 = **cerca de US$ 0,24**. É desprezível perto do tempo liberado.

## 4. O valor depende do volume

| Volume semanal | Horas liberadas por ano | Valor bruto por ano | Leitura |
|---|---|---|---|
| 15 chamados (o volume dos dados da v0) | 8 a 15 horas | R$ 280 a R$ 675 | Não compensa nem a manutenção (R$ 1.920 por ano) |
| 1.000 chamados | 533 a 1.000 horas | R$ 18.667 a R$ 45.000 | Compensa com folga |
| 5.000 chamados | 2.667 a 5.000 horas | R$ 93.333 a R$ 225.000 | Compensa com folga |

Cálculo de cada linha: volume × 48 semanas × tempo liberado por chamado × custo da hora (cenário baixo: 40 s e R$ 35; cenário alto: 75 s e R$ 45). Custos fixos por ano: manutenção de **R$ 1.920** (H5) e API de **menos de US$ 60** mesmo com 5.000 chamados por semana.

**Ponto de equilíbrio:** com o cenário baixo, a v1 se paga a partir de cerca de **100 chamados por semana**. Abaixo disso, a triagem manual é mais barata.

## 5. Ganhos que não entram na conta

- **Menos reclassificação:** chamado na fila errada atrasa a resolução e piora o SLA medido na v0. Com tema em 99% de acerto (**M**), a reclassificação deve cair, mas a taxa atual de reclassificação da Vereda é desconhecida.
- **Urgência mais consistente:** dois atendentes podem dar prioridades diferentes ao mesmo chamado; o modelo aplica sempre a mesma regra.
- **Dados para a v0:** os indicadores da v0 (SLA e reincidência por tema) dependem de o tema estar certo. Triagem melhor deixa esses números mais confiáveis.

## 6. Como validar numa implantação real

1. Medir por 2 semanas o tempo de triagem manual de uma amostra de chamados (substitui H1).
2. Medir o tempo de triagem com a sugestão do Prumo durante o piloto (substitui H2).
3. Pedir o custo real da hora do atendente ao financeiro (substitui H3).
4. Medir os tokens reais por chamado na primeira semana (substitui H6).
5. Medir o acerto em chamados reais, rotulados pelos atendentes: o gabarito da v1 tem só 100 tickets, de três fontes, rotulados por uma pessoa.

## 7. Leitura honesta

- O valor é **tempo liberado do atendente**, não corte de pessoas. Ele vira dinheiro só se o tempo for usado em atendimento.
- **Com o volume dos dados da v0, a v1 não se paga.** Ela só faz sentido numa operação a partir de cerca de 100 chamados por semana.
- As premissas H1 e H2 são as mais fracas e decidem o resultado. Nada aqui deve ser apresentado como número real antes das medições da seção 6.
