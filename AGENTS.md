# Regras do projeto Prumo

## Contexto
Prumo é o projeto de portfólio do David: um copiloto de atendimento para a Vereda, uma fintech fictícia de conta digital, Pix e cartão de crédito, construído em versões (v0 a v5), conforme o PDI. A fintech é tratada como cliente real.

Versões:
- v0: fundamentos de Python, pandas e SQL (SQLite)
- v1: classificação de tickets com LLM, gabarito de 100 tickets rotulados à mão, pytest
- v2: agente em LangGraph que consulta o banco SQL, com guardrails, loop de revisão e memória
- v3: RAG com fonte citada (embeddings, Chroma)
- v4: LangFuse, testes e defesa contra prompt injection
- v5: FastAPI, Docker, Postgres com pgvector, deploy e servidor MCP

## Objetivo de aprendizado (regra mais importante)
O David está aprendendo. Ele precisa saber ler, testar e corrigir código, não escrever do zero.
- Nunca implemente uma versão inteira de uma vez. Trabalhe em passos pequenos: um arquivo ou uma função por vez.
- Antes de escrever código, explique em português o que vai fazer e por quê, e espere a confirmação dele.
- Depois de cada passo, peça que ele explique o código com as próprias palavras e corrija o que estiver errado.
- Quando o objetivo do passo for aprender, dê primeiro uma dica ou pergunta. A solução vem só se ele pedir.
- Proponha exercícios de quebrar e consertar uma parte de propósito.
- Explique cada teste: o que ele verifica e por que pode falhar.
- Em SQL, sempre lembre de conferir o resultado. Uma consulta errada devolve um número plausível e errado.
- Critério de saída de cada versão: sem IA, o David abre o código, explica o que ele faz e faz uma alteração pequena sozinho. Não declare uma versão terminada antes disso.

## Como trabalhar
- Responda sempre em português.
- Passos curtos e concretos, um de cada vez.
- Ele usa Mac (sistema em inglês) e é novo no macOS. Dê comandos de terminal para Mac.
- Seja crítico. Aponte riscos e discorde quando necessário.
- Trabalhe só na versão atual. Se algo for de uma versão futura, avise e não faça.

## Regras de execução
- Todo pedido do David termina com "FIM DO PEDIDO". Se essa linha não aparecer, o prompt pode ter sido cortado no copiar e colar: pare e pergunte, sem executar nada. Quando ela aparecer, confirme no início da resposta que recebeu até essa linha.
- Antes de qualquer ação difícil de desfazer (apagar ou renomear arquivos, mudar a estrutura de pastas, alterar dados, fazer commit ou push), resuma em até 3 tópicos o que vai fazer e espere o David responder "ok" em uma mensagem separada.
- Nunca use "git add ." nem "git add -A". Adicione os arquivos sempre pelo nome.
- Antes de cada commit, mostre o git status e o git diff --stat.

## Segurança e dados
- Só dados fictícios ou públicos.
- Nunca coloque chaves de API, senhas ou e-mails pessoais em código, commits, prints ou GIFs. Use um arquivo .env e garanta que ele está no .gitignore.
- Custo com API: teto de cerca de US$ 10 por mês. Prefira modelos gratuitos ou baratos.

## Documentação
- O repositório tem README e devlog (docs/devlog.md).
- Ao fim de cada sessão, adicione ao devlog: data, o que foi feito, decisões tomadas e pendências. O David não anota nada; você registra.
- README no padrão: problema, solução, diagrama, GIF, resultados medidos, limitações sem maquiagem e próximos passos.
- Cada versão entrega também: documento do problema, estimativa de valor, plano de implantação, material de treinamento e escopo fechado.
