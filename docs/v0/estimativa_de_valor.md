# v0 — Estimativa de valor (Vereda)

> **Aviso:** a Vereda é fictícia. Todos os números de custo e tempo deste documento são **hipóteses** (marcadas com **H**), não medições. Os únicos números medidos vêm dos dados fictícios da v0 (marcados com **M**). O objetivo é mostrar como o valor seria calculado e o que precisaria ser medido numa implantação real.

## 1. O que a v0 muda na rotina

**Hoje (antes do Prumo):** a supervisão exporta os chamados em CSV e monta à mão, em planilha, os números que a gestão cobra: volume, fila, tempo de resolução, prazo (SLA) e reclamação repetida (reincidência).

**Com a v0:** um script carrega o CSV no banco SQLite e as consultas devolvem as 6 respostas de forma padronizada e conferível. O trabalho da supervisão passa a ser rodar as consultas, conferir e interpretar os números.

## 2. Premissas

| # | Premissa | Valor usado | Tipo |
|---|---|---|---|
| H1 | Tempo que cada supervisor gasta por semana consolidando os números à mão | 3 a 4 horas | Hipótese |
| H2 | Supervisores que fazem esse trabalho | 2 | Hipótese |
| H3 | Custo de uma hora de supervisor para a empresa (com encargos) | R$ 60 a R$ 80 | Hipótese |
| H4 | Tempo que continua sendo gasto com a v0 (rodar, conferir, interpretar) | 0,5 hora por supervisor por semana | Hipótese |
| H5 | Semanas de trabalho por ano | 48 | Hipótese |
| H6 | Manutenção da v0 (ajustar o script quando o formato do CSV mudar, conferir) | 1 hora por mês | Hipótese |
| M1 | Volume de chamados | média de 15,5 por semana nas 12 semanas completas | Medido (dados fictícios) |

## 3. Cálculo

**Horas liberadas por semana** = (H1 − H4) × H2

- Cenário baixo: (3 − 0,5) × 2 = **5 horas por semana**
- Cenário alto: (4 − 0,5) × 2 = **7 horas por semana**

**Horas liberadas por ano** = horas por semana × H5

- Cenário baixo: 5 × 48 = **240 horas**
- Cenário alto: 7 × 48 = **336 horas**

**Valor bruto por ano** = horas por ano × H3

- Cenário baixo: 240 × R$ 60 = **R$ 14.400**
- Cenário alto: 336 × R$ 80 = **R$ 26.880**

**Custo de manutenção por ano** = 12 horas × H3 = **R$ 720 a R$ 960**

**Valor líquido por ano** (cenário baixo com a manutenção mais cara; cenário alto com a mais barata):

| Cenário | Valor bruto | Manutenção | Valor líquido |
|---|---|---|---|
| Baixo | R$ 14.400 | R$ 960 | **R$ 13.440** |
| Alto | R$ 26.880 | R$ 720 | **R$ 26.160** |

Custo de infraestrutura: praticamente zero. SQLite e Python rodam no computador do supervisor, sem servidor e sem custo de API.

## 4. Sensibilidade: e se a premissa principal estiver errada?

H1 é a premissa mais fraca. Com cerca de 15 chamados por semana (M1), 3 a 4 horas de consolidação manual podem ser muito tempo. O cálculo de reincidência e de SLA é o mais trabalhoso à mão, mas mesmo assim pode levar menos.

| Horas liberadas por supervisor por semana | Valor bruto por ano (2 supervisores, 48 semanas, R$ 60/h) |
|---|---|
| 2,5 (cenário baixo) | R$ 14.400 |
| 1 | R$ 5.760 |
| 0,5 | R$ 2.880 |

**Ponto de equilíbrio:** a v0 se paga se liberar mais do que a própria manutenção, ou seja, mais de **1 hora por mês** no total. Esse número é robusto: mesmo com premissas bem pessimistas, ele é atingido.

## 5. Ganhos que não entram na conta

Estes ganhos são possíveis, mas **não foram somados** ao valor acima, porque não há como medi-los na v0:

- **Foco em conta:** nos dados fictícios, o tema conta lidera nas três medidas de problema: é o mais lento (mediana de 24,4h, **M**), o com mais chamados fora do SLA (22,0%, **M**) e o com mais reincidência (17,1% dos clientes, **M**). Se a operação agir sobre conta e reduzir a reincidência, cada chamado repetido evitado é retrabalho a menos e um cliente menos insatisfeito. Quanto isso vale depende do custo por chamado, que a Vereda não informou.
- **Números conferíveis:** a mesma consulta devolve sempre o mesmo resultado a partir do mesmo CSV. Isso reduz discussões sobre "qual planilha está certa", mas o ganho é difícil de transformar em reais.

## 6. Como validar numa implantação real

1. Antes de implantar, medir por 2 semanas quanto tempo cada supervisor gasta montando os números (substitui H1 e H2).
2. Pedir ao financeiro o custo real da hora (substitui H3).
3. Depois de implantar, medir por 4 semanas o tempo gasto com a v0 (substitui H4).
4. Pedir o custo médio de um chamado para estimar o valor de reduzir a reincidência (hoje fora da conta).

## 7. Leitura honesta

- O valor da v0 é **tempo liberado**, não corte de custo: ninguém é demitido. Ele só vira dinheiro se as horas liberadas forem usadas em algo útil (por exemplo, atacar os chamados de conta).
- A ordem de grandeza é pequena (dezenas de milhares de reais por ano, no melhor caso), coerente com uma operação de cerca de 15 chamados por semana.
- O maior valor esperado do Prumo vem das versões seguintes (classificação automática na v1, perguntas em português na v2). A v0 cria a base de dados e os indicadores que essas versões vão usar e que servem de linha de base para medir o efeito delas.
