# Prumo

Prumo é o copiloto interno de atendimento da **Vereda**, uma fintech fictícia de conta digital, Pix e cartão de crédito. O projeto é construído em versões (v0 a v5), tratando a Vereda como um cliente real: cada versão entrega código, documento do problema, estimativa de valor, plano de implantação e material de treinamento.

> Todos os dados são fictícios ou públicos. Nenhum número deste repositório descreve um banco ou cliente real.

| Versão | O que entrega | Situação |
|---|---|---|
| v0 | Base de dados e 6 indicadores de atendimento (Python, pandas, SQLite) | Concluída ([detalhes](docs/v0/README.md)) |
| v1 | Classificação de chamados com LLM, medida contra um gabarito de 100 rotulados à mão | Concluída ([detalhes](docs/v1/README.md)) |
| **v2** | **Agente em LangGraph que responde perguntas da gestão a partir do banco** | **Atual** |
| v3 | Sugestão de resposta citando as políticas da Vereda (RAG) | |
| v4 | Observabilidade (LangFuse) e defesa contra prompt injection | |
| v5 | API em produção (FastAPI, Docker, Postgres com pgvector, deploy, servidor MCP) | |

## Problema (v2)

Na v0, as 6 perguntas de negócio da gestão de atendimento foram respondidas com consultas SQL escritas à mão. Quando a gestão quer saber outra coisa ("quantos tickets de cartão chegaram por e-mail em outubro?"), alguém que sabe SQL precisa parar o que está fazendo e escrever uma consulta nova. A resposta demora e muitas perguntas pequenas nem chegam a ser feitas.

Detalhes: [`docs/v2/problema_e_escopo.md`](docs/v2/problema_e_escopo.md).

## Solução (v2)

Um agente em **LangGraph** recebe a pergunta em português no terminal, escreve uma consulta SQL com o **Gemini 3.1 Flash-Lite**, confere a consulta, roda no banco da v0 e responde em português, **sempre mostrando a consulta usada** e, quando há período, as datas consideradas.

- **Guardrail em código, não no prompt:** só um comando, começando com `SELECT` ou `WITH`; o autorizador do próprio SQLite só deixa ler as tabelas `tickets` e `parametros`; toda consulta é embrulhada com `LIMIT 100`. Por cima, a conexão com o banco é só de leitura.
- **Loop de revisão:** se a consulta for recusada pelo guardrail, der erro no SQLite ou voltar vazia, o agente tenta de novo com o motivo da falha, até 3 tentativas. Depois disso, diz que não conseguiu e mostra a última consulta.
- **Memória dentro da conversa:** continuações como "e só os de prioridade alta?" usam as perguntas anteriores da mesma conversa.
- **Recusas:** pedidos de escrita, perguntas que o banco não responde (texto da reclamação, nota de satisfação) e mediana são recusados sem gerar consulta.
- **Regras de negócio no prompt:** data de corte, "esta semana" como semana de calendário, prazos de SLA e a regra de reincidência da v0.
- **Provedor isolado e testável:** a função que chama o modelo entra como parâmetro do agente; os testes usam um modelo de mentira, sem gastar API.

## Diagrama

```mermaid
flowchart LR
    P([Pergunta da gestão<br/>+ histórico da conversa]) --> G[gerar_sql<br/>Gemini 3.1 Flash-Lite]
    G -->|SQL| C[conferir<br/>guardrail em código]
    G -->|pede escrita, mediana<br/>ou dado inexistente| R[recusar]
    C -->|aprovada + LIMIT 100| E[executar<br/>conexão só leitura<br/>data/prumo.db]
    E -->|linhas| S[responder<br/>Gemini + consulta usada]
    C -.->|recusada| G
    E -.->|erro ou vazio| G
    C -.->|3 falhas| D[desistir]
    S --> M[(memória da conversa<br/>InMemorySaver)]
    M -.-> P
```

As setas pontilhadas são o loop de revisão: qualquer falha volta para `gerar_sql` com o motivo, até 3 tentativas.

## Demonstração

![Prumo v2 no terminal: perguntas em português, respostas com a consulta usada, uma continuação e uma recusa](docs/v2/prumo_v2.gif)

## Como rodar (Mac)

```bash
git clone https://github.com/DavidChange/prumo.git
cd prumo
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt

# Criar o banco da v0 (o .db não vai para o Git)
python src/carregar_banco.py --data-corte "2026-11-30 23:59:59"

# Chave de API do Gemini (crie em aistudio.google.com); o .env já é ignorado pelo Git
echo "GEMINI_API_KEY=sua_chave_aqui" > .env

# Conversar com o agente (digite 'sair' para encerrar)
python src/v2/agente.py

# Rodar as 30 perguntas de avaliação (chama a API; alguns minutos por causa do limite gratuito)
caffeinate -i python src/v2/rodar_avaliacao.py

# Medir o acerto (não chama a API)
python src/v2/avaliar_agente.py

# Testes (não chamam a API)
pytest
```

As respostas da rodada de avaliação já estão em `resultados/v2/respostas.jsonl`, então o `avaliar_agente.py` roda sem chave de API.

## Resultados medidos (30 perguntas de resposta conhecida)

| Tipo | Acerto |
|---|---|
| Contagem simples | 10 de 10 |
| Datas e períodos | 6 de 6 |
| Baseadas na v0 (SLA, reincidência, média) | 6 de 6 |
| Continuação (memória) | 4 de 4 |
| Devem ser recusadas | 4 de 4 |
| **Total** | **30 de 30** |

- **Como foi medido:** a nota olha o resultado da consulta, não a frase. O gabarito veio antes do agente: consultas de referência conferidas contra um cálculo independente em pandas (0 divergências) e por amostra.
- **Chamadas à API:** 58 (1,9 por pergunta), dentro do limite gratuito. A estimativa do escopo era de 60 a 180.
- **Loop de revisão:** usado em 1 pergunta (taxa de reincidência de conta), certa na 3ª tentativa. A continuação seguinte (a mesma taxa para Pix) acertou de primeira, reaproveitando a consulta do histórico.
- **Consultas diferentes das de referência, com o mesmo número:** na reincidência, o agente cruzou a tabela com ela mesma em vez de usar `LAG`. Ele monta as consultas a partir das regras, e não copia um modelo.
- **Consultas fora das regras executadas no banco:** zero. **Testes:** 89, sem chamar a API.

Detalhes: [`docs/v2/resultados_avaliacao.md`](docs/v2/resultados_avaliacao.md).

**Valor estimado:** o ganho é o tempo de quem escreve as consultas, que passa a conferir em vez de escrever. Com premissas que são hipóteses, a v2 se paga a partir de cerca de 8 perguntas avulsas por semana; a API custa menos de US$ 1 por 1.000 perguntas. O custo de um número errado que vai para uma decisão não entra na conta. Ver [`docs/v2/estimativa_de_valor.md`](docs/v2/estimativa_de_valor.md).

## Limitações

- **O risco principal é o número plausível e errado, não a consulta que apaga dados.** Entre o agente e um `DELETE` há barreiras em código, uma sobre a outra: a conferência do texto, o autorizador do SQLite e a conexão só leitura (em produção, também a permissão do usuário no banco). Entre o agente e um `WHERE` com o filtro errado não há nenhuma: a consulta é válida, passa pelo guardrail e roda sem erro. O loop pega o filtro errado que devolve zero linhas; o que devolve um número diferente de zero e plausível passa em silêncio. Por isso a resposta sempre mostra a consulta, e o plano de implantação exige conferência humana quando o número vai para uma decisão.
- **Quem escreveu a prova escreveu a cola.** As 30 perguntas e as regras do prompt foram escritas juntas: o prompt já define "esta semana", SLA, reincidência e que mediana não é calculada. O 30 de 30 mede se o agente segue regras explícitas, não se ele entende perguntas do mundo real.
- **Gestor real pergunta fora do roteiro:** sinônimos, métricas sem definição combinada e outras interpretações de período não foram testados.
- **"Atualmente" com base congelada:** o agente escreveu "atualmente existem 8 tickets abertos" sobre dados que param em 30/11/2026.
- **Base pequena e limpa:** 200 tickets, 2 tabelas, nomes de colunas claros. Um banco real tem mais tabelas, nomes confusos e dados sujos.
- **Uma rodada só e amostra pequena:** a variação entre rodadas não foi medida; com 30 perguntas, cada erro vale 3,3 pontos, e 100% em 30 é compatível com um agente que erra algumas vezes em 100.
- **Erros intermediários do loop não ficam gravados:** não se sabe o que falhou nas duas primeiras tentativas da pergunta que usou o loop.
- **Nível gratuito da API:** o Google usa os dados enviados. Aceitável só porque os dados são fictícios; com dados reais, só o nível pago.
- **Terminal, sem interface:** API e tela web ficam para a v5.

## Documentos da v2

- [Problema e escopo fechado](docs/v2/problema_e_escopo.md)
- [Resultados da avaliação](docs/v2/resultados_avaliacao.md)
- [Estimativa de valor](docs/v2/estimativa_de_valor.md)
- [Plano de implantação](docs/v2/plano_de_implantacao.md)
- [Material de treinamento](docs/v2/material_de_treinamento.md)
- [Devlog](docs/devlog.md)

## Próximos passos

- **Perguntas escritas por outra pessoa, sem ver o prompt**, para medir o agente com perguntas do mundo real.
- **Gravar os erros intermediários do loop** na avaliação.
- **Trocar "atualmente" por "até a data de corte"** no prompt de resposta.
- **v3:** sugestão de resposta ao cliente citando as políticas da Vereda, com a fonte (RAG).
- **v4:** registro de custo, latência e de cada etapa do grafo (LangFuse) e defesa contra prompt injection.
