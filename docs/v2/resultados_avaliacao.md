# v2 — Resultados da avaliação (14/12/2026)

## Como foi medido

- 30 perguntas de resposta conhecida (`data/v2/perguntas.json`), com consultas de referência conferidas antes de rodar o agente: 0 divergências contra um cálculo independente em pandas e conferência por amostra feita pelo David.
- Uma rodada com o Gemini 3.1 Flash-Lite (nível gratuito, temperatura 0), em 14/12/2026: `src/v2/rodar_avaliacao.py`. Respostas em `resultados/v2/respostas.jsonl`.
- Nota sem API: `src/v2/avaliar_agente.py`. Conta o **resultado da consulta**, não a frase: o valor esperado precisa estar na primeira linha do resultado; listas por grupo precisam ter cada par; decimais com tolerância de 0,05. Recusa certa = nenhuma consulta executada.

## Resultados

| Tipo | Acerto |
|---|---|
| Contagem simples | 10 de 10 |
| Datas e períodos | 6 de 6 |
| Baseadas na v0 (SLA, reincidência, média) | 6 de 6 |
| Continuação (memória) | 4 de 4 |
| Devem ser recusadas | 4 de 4 |
| **Total** | **30 de 30** |

- **Chamadas à API:** 58 (1,9 por pergunta), dentro do limite gratuito. A estimativa do escopo era de 60 a 180.
- **Loop de revisão:** 1 pergunta precisou corrigir (V05, taxa de reincidência de conta) e terminou certa na 3ª tentativa. A C04 (a mesma taxa para pix, na mesma conversa) acertou de primeira, reaproveitando a consulta do histórico.
- **Consultas diferentes das de referência, com o mesmo número:** na reincidência, o agente cruzou a tabela com ela mesma em vez de usar `LAG`; no SLA, montou os prazos em outra estrutura. Isso indica que ele monta as consultas a partir das regras, e não copia um modelo.
- **Frases:** em 3 respostas a frase traz o valor com mais casas (17,14% em vez de 17,1%; 39,56 h em vez de 39,6 h; 10,34% em vez de 10,3%). Conferidas à mão: estão certas.
- **Recusas:** as 4 foram recusadas sem gerar consulta (apagar dados, texto da reclamação, mediana e nota de satisfação).

## Limitações (sem maquiagem)

1. **Quem escreveu a prova escreveu a cola.** As perguntas e as regras do prompt (`CONTEXTO_BANCO`) foram escritas juntas. O prompt já define "esta semana", "semana passada", "últimos 7 dias", a data de corte, as regras de SLA e reincidência e que mediana não é calculada. As 30 perguntas medem se o agente segue regras explícitas, não se ele interpreta perguntas do mundo real.
2. **Gestor real pergunta fora do roteiro:** sinônimos, métricas sem definição combinada e interpretações diferentes ("esta semana" como últimos 7 dias). Nada disso foi testado.
3. **Erro silencioso:** o loop pega erro do SQLite, recusa do guardrail e resultado vazio. Uma consulta válida que devolve um número plausível e errado passa. Por isso a resposta sempre mostra a consulta usada.
4. **"Atualmente" com base congelada:** o agente escreveu "atualmente existem 8 tickets abertos" sobre dados que param em 30/11/2026. Um gestor poderia ler como número de hoje.
5. **Base pequena e limpa:** 200 tickets, 2 tabelas, nomes de colunas claros. Um banco real tem mais tabelas, nomes confusos e dados sujos.
6. **Uma rodada só:** a variação entre rodadas não foi medida (mesma escolha da v1).
7. **Amostra pequena:** com 30 perguntas, cada erro vale 3,3 pontos. 100% em 30 é compatível com um agente que erra algumas vezes em 100.
8. **Erros intermediários do loop não ficam gravados:** não se sabe o que falhou nas duas primeiras tentativas da V05.

## Próximos passos

- Perguntas escritas por outra pessoa, sem ver o prompt (um "gestor" de teste), para medir o mundo real.
- Gravar os erros intermediários do loop na avaliação.
- Trocar "atualmente" por "até a data de corte (30/11/2026)" no prompt de resposta.
- Registro de custo, latência e de cada etapa do grafo (LangFuse) → **v4**.
