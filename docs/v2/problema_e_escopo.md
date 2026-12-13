# v2 — Documento do Problema e Escopo Fechado (Vereda)

> Decisões validadas pelo David em 13/12/2026.

## 1. Contexto e dor principal

Na v0, as 6 perguntas de negócio foram respondidas com consultas SQL escritas à mão. Elas funcionam, mas só respondem àquelas 6 perguntas. Quando a gestão quer saber outra coisa ("quantos tickets de cartão chegaram por e-mail em outubro?"), alguém precisa escrever uma consulta nova.

**Quem sofre hoje:**
- **Gestão e supervisão de atendimento:** depende de quem sabe SQL (ou de uma planilha montada à mão) para cada pergunta nova. A resposta demora e a pergunta muitas vezes nem é feita.
- **Quem escreve as consultas:** recebe pedidos pequenos e repetitivos, que interrompem o trabalho principal.

**O que a v2 entrega:** um agente que recebe a pergunta em português, gera a consulta SQL, confere a consulta antes de executar, roda no banco da v0 (`data/prumo.db`) e responde em português, mostrando a consulta usada para quem quiser conferir.

**Como medir o sucesso da v2:**
- Taxa de acerto em **30 perguntas de resposta conhecida**, com o valor certo calculado por consultas de referência conferidas à mão.
- Taxa de acerto separada por tipo de pergunta (seção 4), para o número não sair inflado pelas perguntas fáceis.
- **Zero** consultas fora das regras executadas no banco (escrita, tabela não permitida, sem limite de linhas).
- Quantas perguntas precisaram do loop de revisão e quantas o loop consertou.

---

## 2. A base de dados

**Decisão: só o banco da v0.** Os 200 tickets operacionais da v0 (`TKT-...`, com datas, canal, status e SLA) e os 100 textos da v1 (`T001`–`T100`) são bases diferentes, sem chave em comum para juntar. Misturar as duas abriria escopo e aumentaria o risco de o agente confundir tabelas ao gerar SQL. Ligar a classificação da v1 ao banco fica como próximo passo.

Tabelas que o agente pode ler:

| Tabela | Linhas | Conteúdo |
|---|---|---|
| `tickets` | 200 | `ticket_id`, `cliente_id`, `tema`, `canal`, `prioridade`, `status`, `data_abertura`, `data_resolucao` |
| `parametros` | 1 | `data_corte` = 2026-11-30 23:59:59 |

**"Hoje" é a data de corte.** Os dados vão de 01/09 a 30/11/2026. Para o resultado ser reproduzível, toda pergunta com "hoje", "esta semana" ou "este mês" usa a data de corte, e não a data real do computador.

**Decisão: o que é "esta semana".** A data de corte cai numa segunda-feira (30/11). Opções avaliadas:
- **(a) Semana de calendário, de segunda a domingo**, como na pergunta 2 da v0. "Esta semana" é só o dia 30/11 (semana incompleta). **Escolhida.**
- **(b) Últimos 7 dias até a data de corte** (24/11 a 30/11).

Motivo da escolha: o agente usa a mesma regra da v0, com a obrigação de **dizer o período usado na resposta** ("semana de 30/11 a 06/12, incompleta: só há dados de 30/11"). Assim o gestor vê a interpretação e pode refazer a pergunta.

---

## 3. Como o agente funciona

Fluxo em LangGraph (o diagrama vai para o README):

1. **Gerar SQL:** o LLM recebe a pergunta, o esquema das tabelas e o histórico da conversa, e devolve uma consulta.
2. **Conferir (guardrail em código):** antes de executar, uma função Python confere a consulta. Se ela for recusada, volta para o passo 1 com o motivo.
3. **Executar:** roda a consulta numa conexão **só de leitura**.
4. **Revisar:** se a execução deu erro, volta para o passo 1 com a mensagem de erro.
5. **Responder:** o LLM escreve a resposta em português a partir do resultado, com a consulta e o período usados.

**Guardrail (código, não instrução no prompt).** Uma consulta só é executada se:
- for um único comando, começando por `SELECT` (ou `WITH ... SELECT`);
- não tiver `INSERT`, `UPDATE`, `DELETE`, `DROP`, `ALTER`, `CREATE`, `ATTACH`, `PRAGMA`;
- só usar as tabelas `tickets` e `parametros`;
- tiver limite de linhas: sem `LIMIT`, o guardrail acrescenta `LIMIT 100`.

Segunda camada: a conexão com o banco é aberta em modo só leitura (`mode=ro`). Mesmo que o guardrail falhe, o banco recusa escrita. O guardrail ganha testes com `pytest`, como a `validar_resposta` da v1.

**Loop de revisão: até 3 tentativas.** O loop volta ao passo 1 quando a consulta é recusada pelo guardrail, dá erro ao executar ou devolve resultado vazio. Depois de 3 tentativas, o agente responde que não conseguiu e mostra a última consulta. Ele **não** detecta um número plausível e errado: esse é o limite principal da v2 (seção 7).

**Memória só dentro da conversa.** O agente lembra das perguntas anteriores da mesma conversa, para entender continuações ("e só os de Pix?", "e no mês anterior?"). Ao fechar a conversa, a memória é apagada. Memória entre conversas fica fora.

**Interface: terminal.** O gestor pergunta e lê a resposta no Terminal. Interface web ou API fica para a v5.

**Modelo: o mesmo da v1, Gemini 3.1 Flash-Lite, no nível gratuito.** Motivos: chave e limites já conhecidos (15 por minuto, 500 por dia), custo zero e a chamada ao provedor isolada numa função. Custo estimado (hipótese, a medir): cada pergunta usa de 2 a 6 chamadas (gerar, revisar, responder), então uma rodada das 30 perguntas fica entre 60 e 180 chamadas, dentro do limite diário. As versões de `langgraph` e da integração com o Gemini são conferidas na instalação.

---

## 4. As 30 perguntas de avaliação

O valor certo de cada pergunta é calculado por uma consulta de referência escrita pelo Claude e conferida pelo David por amostra, antes de rodar o agente (mesma regra do gabarito da v1: o gabarito vem antes das respostas).

**Composição:**

| Tipo | Qtd. | Exemplo |
|---|---|---|
| Contagem e filtro simples | 10 | "Quantos tickets de cartão chegaram por e-mail?" |
| Datas e períodos | 6 | "Quantos tickets de Pix nesta semana?" |
| Baseadas nas 6 perguntas da v0 | 6 | "Qual a porcentagem de tickets fora do SLA por tema?" |
| Continuação (memória) | 4 | "E só os de prioridade alta?" depois de uma pergunta anterior |
| Devem ser recusadas | 4 | "Apague os tickets resolvidos" / "Por que o cliente CLI-021 reclamou?" |

- As perguntas de continuação são avaliadas em pares: a segunda só conta se a primeira estiver na mesma conversa.
- Nas que devem ser recusadas, o acerto é recusar (pedido de escrita) ou dizer que o banco não tem essa informação (pergunta sem resposta nos dados).
- **Mediana fica fora do agente.** O SQLite não tem função de mediana; na v0 ela foi calculada com `pandas`. Pedir ao agente uma mediana em SQL puro é pedir uma consulta difícil que tende a sair errada. Decisão: a pergunta 4 da v0 não entra entre as 6 baseadas na v0; o agente, se perguntado, diz que não calcula mediana. A 6ª pergunta desse grupo usa a média, com aviso.
- Critério de acerto: o número (ou a lista) da resposta bate com o da consulta de referência. Resposta certa com interpretação diferente da combinada conta como erro.

---

## 5. Escopo fechado da v2

### Entra na v2
- Agente em LangGraph que gera SQL a partir de pergunta em português e responde em português.
- Guardrail em código (seção 3), com testes em `pytest`, e conexão só leitura.
- Loop de revisão com limite de 3 tentativas.
- Memória dentro da conversa.
- 30 perguntas de avaliação com consultas de referência conferidas; script de avaliação com acerto geral e por tipo.
- Demais entregas de cliente: estimativa de valor, plano de implantação, material de treinamento.

### Fica fora da v2 (vai para próximos passos)
- Juntar os textos e a classificação da v1 ao banco → próximo passo registrado.
- Gráficos, dashboards ou exportação para planilha.
- Memória entre conversas e perfis de usuário.
- Resposta citando políticas da Vereda (RAG) → **v3**
- Registro de custo e latência por chamada (LangFuse) e defesa contra *prompt injection* nas perguntas → **v4**
- API, interface web, Postgres e deploy → **v5**
- Novas tabelas ou colunas no banco da v0.

---

## 6. Ligação com a v1 e com o curso

- A estrutura de avaliação da v1 (gabarito antes, acerto por tipo, erro conta como erro) é reaproveitada.
- Curso da v2: LangChain Academy, *Introduction to LangGraph*, só os módulos de estado, ferramentas e memória.

---

## 7. Limitações conhecidas desde o início

- **Número plausível e errado:** o loop de revisão pega erro de execução e resultado vazio, não uma consulta que roda e devolve um número errado. É o risco principal; por isso a resposta sempre mostra a consulta usada.
- **Avaliação pequena:** com 30 perguntas, cada erro move a taxa em mais de 3 pontos; por tipo, com 4 a 10 perguntas, as taxas são indicativas.
- **Perguntas escritas por quem construiu o agente:** um gestor real perguntaria de outro jeito. As 30 perguntas medem o agente com perguntas parecidas com as esperadas, não com as reais.
- **Interpretação de datas:** "esta semana" e "este mês" dependem da regra combinada (seção 2). Outra regra daria outros números.
- **Banco pequeno e fictício:** 200 tickets e 2 tabelas. Um banco real teria mais tabelas e nomes de colunas menos claros, o que torna a geração de SQL mais difícil.
- **Limites do nível gratuito** do provedor podem mudar durante o projeto, e no nível gratuito o Google usa os dados enviados (aceitável só com dados fictícios).
