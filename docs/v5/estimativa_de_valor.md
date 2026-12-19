# v5 — Estimativa de valor (Vereda)

> **Aviso:** a Vereda é fictícia. **H** = hipótese, a trocar por medição. **M** = medido neste projeto. Os ganhos por atendente vêm da estimativa da v3, que também é feita de estimativas e hipóteses.

## 1. O que a v5 muda

A v5 não responde melhor que a v4: os prompts são os mesmos. Ela muda **quem consegue usar**.

| Situação | Até a v4 | Com a v5 |
|---|---|---|
| Onde o atendente usa | Terminal de um computador preparado | Qualquer sistema que chame a API, ou um assistente com MCP |
| Instalação | Manual, com dois bancos locais | Um comando no Docker, um banco só |
| CPF, cartão e senha com números | Vão para o provedor do modelo | Saem mascarados antes |
| Quem pode usar | Quem tem acesso ao computador | Quem tem a chave do perfil, com limite de uso |

Por isso, a v5 **não cria um ganho novo: ela permite colher o da v3**, que no terminal ficaria restrito a um piloto.

## 2. Premissas

| # | Premissa | Valor | Tipo |
|---|---|---|---|
| V3 | Ganho bruto por atendente por ano (estimativa da v3) | R$ 420 a R$ 7.140 | Estimativa e hipótese |
| H1 | Manutenção da v3 por ano | R$ 5.760 | Hipótese da v3 |
| H2 | Manutenção da API (atualizações, chaves, acompanhamento): 4 h por mês a R$ 80 | R$ 3.840 por ano | Hipótese |
| H3 | Hospedagem paga, sem pausa, com banco pago: US$ 30 por mês, câmbio de R$ 5,50 | R$ 1.980 por ano | Hipótese |
| H4 | Integração com a tela do atendente: 80 h a R$ 120, uma vez só | R$ 9.600 | Hipótese |

## 3. A conta

- **Custo fixo por ano:** 5.760 + 3.840 + 1.980 = **R$ 11.580**
- **Custo no primeiro ano,** com a integração: **R$ 21.180**

| Atendentes | Ganho bruto por ano | Primeiro ano | Anos seguintes |
|---|---|---|---|
| 10 | R$ 4.200 a R$ 71.400 | de −R$ 16.980 a +R$ 50.220 | de −R$ 7.380 a +R$ 59.820 |
| 30 | R$ 12.600 a R$ 214.200 | de −R$ 8.580 a +R$ 193.020 | de +R$ 1.020 a +R$ 202.620 |
| 100 | R$ 42.000 a R$ 714.000 | de +R$ 20.820 a +R$ 692.820 | de +R$ 30.420 a +R$ 702.420 |

**Ponto de equilíbrio no primeiro ano:** 51 atendentes no cenário baixo e 3 no alto.

**Com 30 atendentes e o cenário baixo, a v5 não se paga no primeiro ano,** e nos seguintes sobra quase nada. A decisão depende de medir o ganho real por atendente num piloto, antes de pagar a integração.

**A hipótese mais frágil é a H4.** Ninguém do projeto tem experiência com integração de sistemas numa empresa financeira, e as 80 horas não incluem aprovação de segurança, homologação nem fila da TI. Se forem 200 horas:

| Integração | Custo no primeiro ano | Equilíbrio no primeiro ano, do cenário baixo ao alto |
|---|---|---|
| 80 horas | R$ 21.180 | 51 a 3 atendentes |
| 200 horas | R$ 35.580 | 85 a 5 atendentes |

O número certo vem da TI da Vereda, antes de decidir a integração.

## 4. O que não está na conta

- O ganho da v1 (triagem) e da v2 (perguntas da gestão), que usam a mesma API.
- O custo do modelo, pequeno perto do resto: por mil chamadas no nível pago, US$ 0,18 na v1, US$ 0,40 na v2 e US$ 0,26 na v3 (**M**, v4).
- O risco evitado com a máscara. Não há valor em reais, porque faltam dados da operação.

## 5. Como validar

1. Piloto com 5 atendentes usando o `/docs` ou um assistente, sem integração. Custo adicional baixo.
2. Medir o tempo por pergunta com e sem o Prumo, e quantas perguntas por dia precisam de pesquisa.
3. Trocar o valor da linha V3 pelo medido e refazer a tabela.
4. Só então decidir a integração.
