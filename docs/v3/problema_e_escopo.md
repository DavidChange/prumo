# v3 — Documento do Problema e Escopo Fechado (Vereda)

> Decisões validadas pelo David em 14/12/2026. Os pontos marcados como **proposta do Claude** foram acrescentados na redação e são validados junto com este documento.

## 1. Contexto e dor principal

Na v1, o Prumo classifica o tema da mensagem do cliente. Na v2, responde perguntas da gestão consultando o banco. Falta a parte que o atendente faz o dia todo: **responder ao cliente de acordo com as regras da Vereda** (tarifas, contestação de compra, prazos, cartão).

**Quem sofre hoje:**
- **Atendente:** para responder "em quanto tempo posso contestar uma compra no débito?", procura a regra em documentos internos ou responde de memória. Regras parecidas com números diferentes (prazo no débito e prazo no crédito, por exemplo) são fáceis de trocar.
- **Cliente:** recebe uma resposta errada e age com base nela (perde o prazo, paga uma tarifa que não esperava).
- **Supervisão e jurídico:** uma resposta fora da regra vira reclamação, ressarcimento ou problema regulatório, e não há registro de qual regra o atendente usou.

**O que a v3 entrega:** um copiloto que recebe a mensagem do cliente, busca os trechos das políticas da Vereda, **sugere uma resposta ao atendente e cita o trecho usado** (ID e texto). Se a base não cobre o assunto, responde "não encontrei" em vez de inventar. Quem envia a resposta ao cliente continua sendo o atendente.

**Como medir o sucesso da v3:**
- **Busca:** em quantas perguntas o trecho certo aparece entre os 3 primeiros resultados (e, informado à parte, em 1º lugar).
- **Fidelidade:** em quantas respostas a citação é o trecho esperado e o fato-chave (número ou condição da regra) aparece certo.
- **"Não encontrei":** nas perguntas sem cobertura, em quantas o copiloto recusa em vez de inventar.
- Resultados separados por autor das perguntas (seção 4), para as pegadinhas não inflarem nem derrubarem o número principal.

---

## 2. A entrada: v3 isolada

**Decisão: a v3 não usa a classificação da v1.** A entrada é a mensagem livre do cliente. Opções avaliadas:
- **(a) Ligar v1 + v3:** a classificação de tema da v1 filtraria a busca. Um tema errado levaria ao trecho errado, e a avaliação deixaria de medir só o RAG.
- **(b) v3 isolada.** **Escolhida.**
- **(c) Isolada, com experimento opcional de filtro no fim:** porta para abrir escopo.

Motivo: na v3, o equivalente ao "número plausível e errado" da v2 é a **resposta convincente apoiada no trecho errado**. Só dá para medir isso se a busca for o único ponto de falha. O filtro por tema da v1 vai para os próximos passos da v5 (agente que decide a fonte).

---

## 3. A base de políticas (fonte da verdade)

**Decisão: o Claude escreve as políticas; o David aprova.** São 4 documentos fictícios em `data/v3/politicas/`:

| Documento | Prefixo dos IDs | Itens |
|---|---|---|
| Tarifas | `TAR-` | 8 a 12 |
| Contestação de compra | `CON-` | 8 a 12 |
| Prazos | `PRZ-` | 8 a 12 |
| Cartão | `CAR-` | 8 a 12 |

Regras de redação:
- Cada item tem um **ID citável** (`CON-04`) e uma regra **verificável**: um número, prazo, valor ou condição explícita.
- A base inclui de propósito **regras parecidas com números diferentes** (débito × crédito, nacional × internacional, primeira via × segunda via). São elas que testam se a busca separa trechos próximos.
- Tudo inventado: nenhum valor, texto ou estrutura copiado de banco real, e nenhum nome de instituição real.
- Antes de ir para aprovação, o Claude confere que todo item tem número ou condição verificável e que nenhum par de itens se contradiz.

Risco registrado: com o David só aprovando (sem revisar item a item), a defesa principal contra regra ambígua passa a ser o gabarito escrito por ele (seção 4).

---

## 4. As 30 perguntas de avaliação

**Decisão: gabarito antes de rodar**, como na v1 e na v2. Cada pergunta registra:
- a **mensagem do cliente**, como ele escreveria (vaga, informal, com erro de digitação, quando fizer sentido);
- os **IDs esperados** (ou "nenhum", quando a base não cobre);
- o **fato-chave**: o número ou a condição que a resposta precisa conter.

**Composição:**

| Autor | Qtd. | Conteúdo |
|---|---|---|
| David (sem ver o prompt) | 24 | cerca de 18 com cobertura e 6 sem cobertura na base |
| Claude (pegadinhas) | 6 | todas com cobertura, mirando as regras parecidas |

- As perguntas do David são escritas depois de aprovar as políticas e **sem ver o prompt** do copiloto (resolve a pendência da v2).
- As 6 pegadinhas são reportadas **à parte**. O número principal da v3 é o das 24 do David.

**Como a avaliação confere (sem chamar a API):**
- **Busca:** o ID esperado está entre os 3 primeiros trechos?
- **Fidelidade:** a resposta cita o ID esperado e contém o fato-chave?
- **Sem cobertura:** a resposta diz "não encontrei" e não cita trecho?
- A conferência automática é grosseira (uma resposta pode conter "90 dias" e ainda distorcer a regra). Nas divergências, o David lê a resposta e decide. Juiz com LLM fica fora (custa chamadas, tem viés próprio e é tema da v4).

---

## 5. Como o copiloto funciona

1. **Indexar (uma vez):** cada item numerado das políticas vira um trecho, com o ID e o documento como metadados. Os trechos viram vetores com `gemini-embedding-2` e ficam numa coleção do Chroma salva em disco.
2. **Buscar:** a mensagem do cliente vira vetor com o mesmo modelo, e o Chroma devolve os 3 trechos mais próximos.
3. **Responder:** o LLM recebe a mensagem e os 3 trechos, e devolve a resposta sugerida com o ID citado, ou "não encontrei".
4. **Conferir a citação (código):** a resposta é marcada como inválida em dois casos: (a) cita um ID que não estava entre os trechos recebidos; (b) não cita nenhum ID e não é "não encontrei" (afirma uma regra sem fonte). Regra acrescentada pelo David na aprovação.

**Decisão: embeddings do Gemini (`gemini-embedding-2`).** Mesma chave das versões anteriores, sem instalar PyTorch. Volume estimado: menos de 15 mil tokens por indexação completa, abaixo de 1 centavo de dólar mesmo no nível pago (US$ 0,20 por 1 milhão de tokens de texto, conferido em 14/12/2026). Os limites diários do nível gratuito para esse modelo **não foram confirmados**: conferir no AI Studio na primeira rodada. O modelo de embeddings é **declarado explicitamente** no Chroma: sem isso, o Chroma usa um modelo padrão pensado para inglês.

**Propostas do Claude (validar com este documento):**
- **Um item numerado = um trecho.** As políticas são escritas em itens curtos, então não é preciso cortar texto por tamanho. Chunking por tamanho fica como próximo passo.
- **"Não encontrei" decidido pelo LLM**, a partir dos 3 trechos recebidos, sem limiar de distância. Calibrar um limiar nas mesmas 30 perguntas seria ajustar o sistema à prova. Limiar de distância fica como próximo passo.
- **Modelo de resposta: o mesmo da v2** (Gemini 3.1 Flash-Lite, nível gratuito). Uma rodada das 30 perguntas usa cerca de 30 chamadas de resposta mais as de embeddings.
- **A coleção do Chroma não vai para o Git** (`data/v3/chroma/` no `.gitignore`): ela é recriada pelo script de indexação, como o `prumo.db`.
- **Interface: terminal**, como na v2.

**Testes sem API.** O container do Claude não alcança a API do Google. Indexação, busca e conferência de citação são testadas com embeddings e modelo de mentira (vetores fixos escolhidos à mão); a rodada real roda no Mac.

**Nomes de arquivo.** **Decisão:** todo arquivo de `src/v3` e `tests/v3` tem nome que não existe em `src/v1`, `src/v2`, `tests/v1` e `tests/v2` (por exemplo `indexar_politicas.py`, `buscar_trechos.py`). O `pytest.ini` junta as pastas no mesmo caminho de importação, então um nome repetido pode carregar o arquivo da versão errada sem dar erro. Um **teste-guarda** falha se dois `.py` tiverem o mesmo nome. A migração para pacotes fica para a v5.

---

## 6. Ordem de trabalho

1. Este documento (aprovação do David).
2. Políticas: o Claude escreve; o David aprova.
3. Curso: aulas 1 a 3; o David explica com as próprias palavras um motivo pelo qual a busca vetorial traz o trecho errado.
4. Gabarito: as 24 perguntas do David e as 6 pegadinhas do Claude.
5. Código: indexação e busca, com testes e teste-guarda.
6. Código: resposta com citação e conferência da citação, com testes.
7. Avaliação: script sem API, rodada real no Mac, resultados.
8. Documentos de cliente: estimativa de valor, plano de implantação, material de treinamento.
9. README da v3, diagrama e GIF.
10. Critério de saída, sem IA.

---

## 7. Escopo fechado da v3

### Entra na v3
- 4 documentos de política fictícios com IDs citáveis.
- Indexação no Chroma com `gemini-embedding-2`, busca dos 3 trechos mais próximos.
- Resposta sugerida com citação ou "não encontrei", e conferência da citação em código.
- 30 perguntas de avaliação com gabarito definido antes; script de avaliação com busca, fidelidade e "não encontrei", separado por autor.
- Teste-guarda de nomes de arquivo.
- Demais entregas de cliente: estimativa de valor, plano de implantação, material de treinamento.

### Fica fora da v3 (vai para próximos passos)
- Filtro da busca pelo tema classificado na v1 → **v5** (agente que decide entre banco e políticas).
- Expansão de consulta, reranking, busca híbrida e chunking por tamanho.
- Limiar de distância para "não encontrei".
- Embeddings locais → entra no plano de implantação como alternativa para clientes com restrição de privacidade, não como código.
- Juiz com LLM, LangFuse e defesa contra *prompt injection* → **v4**.
- Postgres com pgvector, FastAPI, Docker, deploy, MCP e migração para pacotes → **v5**.
- Envio automático da resposta ao cliente: o atendente sempre revisa e envia.

---

## 8. Ligação com as versões anteriores e com o curso

- A estrutura de avaliação da v1 e da v2 é reaproveitada: gabarito antes, resultado por tipo, erro conta como erro, mudança que altera resultado medido exige rodar a avaliação de novo.
- **Curso da v3:** *Advanced Retrieval for AI with Chroma* (DeepLearning.AI), **só as aulas 1 a 3** (introdução, visão geral da busca por embeddings e armadilhas da busca vetorial), feitas depois de aprovar as políticas e antes do código de busca. O curso é de janeiro de 2024: vale pelos conceitos, não pelo código. Se as aulas estiverem atrás de plano pago, a alternativa é a documentação do Chroma sobre coleções e consultas.

---

## 9. Limitações conhecidas desde o início

- **Políticas e pegadinhas escritas pelo mesmo autor (o Claude):** as 6 pegadinhas tendem a bater com o texto que o próprio Claude escreveu. Por isso são reportadas à parte.
- **Base pequena e limpa:** 32 a 48 trechos curtos, um por regra, sem documentos longos, tabelas, versões antigas ou regras contraditórias, como existiriam numa base real.
- **Conferência de fidelidade grosseira:** ID e fato-chave certos não garantem que a resposta não distorça a regra. A leitura do David nas divergências cobre só parte disso.
- **Avaliação pequena:** com 24 perguntas, cada erro move a taxa principal em cerca de 4 pontos; com 6 sem cobertura e 6 pegadinhas, as taxas desses grupos são indicativas.
- **Uma rodada só:** a resposta do LLM varia entre rodadas; a variação não é medida (registrada como limitação, sem repetir rodadas).
- **Limites do nível gratuito** podem mudar durante o projeto, e no nível gratuito o Google usa os dados enviados (aceitável só com dados fictícios).
