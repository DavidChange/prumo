# v3 — Resultados da avaliação (15/12/2026)

## Como foi medido

- 30 perguntas com gabarito definido antes de qualquer código (`data/v3/gabarito_v3.json`, commit `7d57ade`): **24 escritas pelo David** sem ver o prompt (18 com cobertura na base e 6 sem) e **6 pegadinhas escritas pelo Claude**, que miram as regras parecidas e são reportadas à parte.
- Uma rodada com `gemini-embedding-2` (busca) e Gemini 3.1 Flash-Lite (resposta, temperatura 0), em 15/12/2026: `src/v3/rodar_avaliacao_rag.py`, 60 chamadas. Respostas em `resultados/v3/respostas.jsonl`.
- Conferência automática sem API (`src/v3/avaliar_respostas_rag.py`): busca no top-3, esperado em 1º lugar, citação válida com os IDs esperados, números do fato-chave na resposta e "não encontrei" válido. O fato-chave é texto livre, então o código só confere os números.
- **Leitura do David:** todas as respostas com cobertura, com veredito nas divergências e nos fatos sem número. Relatório completo em `resultados/v3/relatorio_automatico.md`.

## Resultados — perguntas do David (número principal)

| Medida | Resultado |
|---|---|
| Busca: trecho esperado no top-3 | 17 de 18 |
| Busca: trecho esperado em 1º lugar | 17 de 18 |
| Citação válida com os IDs esperados | 17 de 18 |
| Números do fato-chave na resposta (automático) | 11 de 12 |
| Resposta fiel à política (leitura do David) | 16 de 18 |
| Sem cobertura: "não encontrei" | 6 de 6 |
| **Respostas certas e utilizáveis** | **22 de 24** |

As duas que falharam:

- **P10 — falha de busca, com saída segura.** "Qt tempo vcs demoram pra dar o resultado" (de uma compra contestada). A CON-06 (análise em até 45 dias) ficou fora do top-3; vieram CON-04, CON-02 e CON-01. O copiloto respondeu "não encontrei", sem usar um prazo errado. Hipótese do David: a mensagem não usa palavras da CON-06 ("análise", "contestação") e o peso ficou em "compra estranha no cartão" + "quanto tempo", que combina com os títulos "Prazo para contestar"; os três trechos irmãos de prazo ocuparam as 3 vagas.
- **P13 — erro de fidelidade, com valor certo.** A resposta diz "como o dano foi causado **pelo uso**, a segunda via custa R$ 15,00"; a TAR-06 diz "dano causado **pelo cliente**". "Pelo uso" abre espaço para o cliente alegar desgaste ou defeito, que é gratuito. Veredito do David: erro. A conferência automática não pegou (o número estava certo): é o risco assumido no plano.

Também observado:

- Em todas as perguntas em que o esperado entrou no top-3, ele veio em 1º lugar.
- Nas perguntas sem cobertura com isca, o modelo não usou a regra vizinha: P07 (parcelamento) com a CAR-06 do rotativo no top-3, P15 (valor de Pix) com a TAR-04 no top-3, P23 (valor de saque) com a TAR-02 no top-3.
- P14 diz "no momento, só é possível" (a regra não é temporária). Veredito do David: aceitável, floreio que não muda a regra.
- Respostas com informação a mais, correta e citada: P02, P03, P13 (prazo da CAR-02), P22.

## Resultados — pegadinhas do Claude (à parte)

| Medida | Resultado |
|---|---|
| Busca: trecho esperado no top-3 | 6 de 6 |
| Busca: trecho esperado em 1º lugar | 6 de 6 |
| Citação válida com os IDs esperados | 6 de 6 |
| Números do fato-chave na resposta | 6 de 6 |

Não entram no número principal: foram escritas por quem escreveu as políticas e o prompt (que tem uma instrução genérica sobre trechos parecidos).

## Limitações (sem maquiagem)

1. **Base pequena, limpa e escrita para ser citável:** 40 trechos curtos, um por regra, com números explícitos e sem contradições. Uma base real tem documentos longos, versões antigas, exceções espalhadas e regras que se contradizem.
2. **Amostra pequena:** com 18 perguntas com cobertura, cada erro vale 5,6 pontos; com 6 sem cobertura, 16,7 pontos. 22 de 24 é compatível com um copiloto que erra mais em 100 perguntas.
3. **Uma rodada só:** a variação entre rodadas não foi medida.
4. **Conferência automática grosseira:** confere ID e número, não a condição. A P13 passou nela com a condição distorcida; só a leitura pegou.
5. **Autor das perguntas conhece a base:** o David leu e aprovou as políticas antes de escrever as perguntas. Um cliente real não conhece os títulos dos trechos.
6. **Distância não é confiança:** o "não encontrei" é decidido pelo modelo, não por um limite de distância. A P10 mostra que o modelo recusa quando o trecho não veio, mas uma pergunta sem cobertura com um trecho muito parecido pode levar a uma resposta errada.

## Próximos passos

- P10: testar k = 5 e um título mais completo na CON-06 ("Prazo de análise da contestação"). **Não foi feito agora:** mudar a base ou a busca olhando a pergunta que falhou ajustaria o sistema à prova; precisa de perguntas novas para medir.
- Reforçar no prompt que condições da regra ("causado pelo cliente") são copiadas como estão, e medir com perguntas novas.
- Perguntas de clientes reais (ou de quem não leu a base) para a Fase 0 da implantação.
