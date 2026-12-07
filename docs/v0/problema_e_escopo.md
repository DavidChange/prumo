# v0 — Documento do Problema e Escopo Fechado (Vereda)

## 1. Contexto e dor principal

A **Vereda** é uma fintech fictícia de conta digital, Pix e cartão de crédito. O **Prumo** é o copiloto interno de atendimento que está sendo construído em versões para apoiar a operação.

Na rotina de atendimento bancário, a gestão cobra principalmente dois indicadores:
1. **Prazo (SLA):** resolver cada chamado dentro do prazo combinado conforme a prioridade.
2. **Reclamação repetida (reincidência):** acompanhar cada demanda até o fim para que ela seja resolvida de verdade e o cliente não precise voltar abrindo uma nova reclamação sobre o mesmo assunto.

**Quem sofre hoje:**
- **Gestão e supervisão de atendimento:** os registros de chamados ficam espalhados em arquivos CSV exportados do sistema de tickets. Sem uma base consultável nem consultas padronizadas, leva tempo consolidar números em planilha e fica difícil enxergar onde o SLA está estourando ou quais temas geram mais reincidência.
- **Atendentes:** sem visibilidade clara de gargalos e demandas que voltam, gastam tempo com retrabalho.
- **Clientes da Vereda:** quando um problema não é resolvido até o fim, o cliente precisa acionar o suporte novamente.

**Como medir o sucesso da v0:**
- Todos os tickets do CSV carregados de forma reproduzível em uma tabela SQLite via script Python.
- As **6 perguntas de negócio** abaixo respondidas de maneira auditável, com conferência manual dos resultados por amostra (para garantir que nenhuma consulta devolva um número plausível, porém errado).

---

## 2. Perguntas de negócio da v0 (6 no total)

1. **Volume por tema:** quantos tickets chegam por tema (`Pix`, `cartão`, `conta`, `contestação/fraude`)?
2. **Volume por semana:** qual o volume de tickets abertos por semana?
3. **Fila por status e prioridade:** quantos tickets estão abertos vs. resolvidos, por prioridade?
4. **Tempo mediano de resolução por tema:** qual o tempo mediano de resolução por tema (em **horas corridas**, sem descontar fins de semana ou horário comercial), considerando **apenas tickets resolvidos**?
   - **Por que mediana e não média:** casos extremos (*outliers* — por exemplo, uma contestação complexa que levou muitos dias) puxam a média para cima e distorcem o tempo típico real da operação. A mediana mostra o valor central sem sofrer essa distorção.
   - **Por que tickets abertos ficam fora:** um ticket aberto ainda não tem data de resolução; incluí-lo na conta distorceria o indicador.
   - **Nota técnica:** como o SQLite não tem função pronta de mediana, esse cálculo pode ser feito com `pandas` sobre os dados lidos do banco.
5. **Tickets fora do SLA por tema:** qual a porcentagem de tickets fora do SLA por tema?
   - Para a v0, adotamos **SLAs fictícios** por prioridade, medidos em **horas corridas** (sem descontar fins de semana ou horário comercial) *(valores definidos apenas para simulação da Vereda, não representam regra real de nenhuma instituição)*:
     - **Alta:** até **24 horas corridas**
     - **Média:** até **48 horas corridas**
     - **Baixa:** até **72 horas corridas**
   - **Regra de cálculo do SLA:** um ticket está fora do SLA se (a) foi resolvido e o tempo entre abertura e resolução passou do SLA da sua prioridade, ou (b) ainda está aberto e o prazo do SLA venceu antes da data de corte. Tickets abertos ainda dentro do prazo não entram na conta.
6. **Reincidência por cliente e por tema:** quais clientes abriram **2 ou mais tickets sobre o mesmo tema em até 30 dias**? E qual a **taxa de reincidência por tema**?
   - A janela de 30 dias conta por **data de calendário**, ignorando a hora: um ticket é reincidente se a data de abertura dele menos a data de abertura do ticket anterior do mesmo cliente no mesmo tema for de **0 a 30 dias** (30 dias = reincidente; 31 dias = não reincidente).
   - A taxa de reincidência por tema mede, entre os clientes que abriram chamado naquele tema, qual porcentagem voltou a abrir outro chamado no mesmo tema em até 30 dias.
   - **Nota de limitação:** tickets abertos nos últimos 30 dias antes da data de corte ainda não tiveram tempo de reincidir, então a taxa desse período tende a sair subestimada.

---

## 3. Requisitos mínimos dos dados (fictícios)

Os dados serão 100% fictícios (nenhum dado real de cliente) e serão criados no próximo passo. Cada ticket no CSV precisa ter, no mínimo, as seguintes colunas:

- `ticket_id`: identificador único do ticket
- `cliente_id`: identificador fictício do cliente
- `tema`: tema do chamado (`pix`, `cartao`, `conta`, `contestacao_fraude`)
- `canal`: canal de entrada (ex.: `chat_app`, `email`, `telefone`)
- `prioridade`: `alta`, `media` ou `baixa`
- `status`: `aberto` ou `resolvido`
- `data_abertura`: data/hora de abertura do ticket
- `data_resolucao`: data/hora de resolução do ticket (**vazia** quando `status` for `aberto`)

**Data de corte fixa:**
- A data de corte é 2026-11-30 23:59:59, último instante do período coberto pelos dados fictícios (2026-09-01 a 2026-11-30). Todos os cálculos que dependem de "hoje" usam essa data, para garantir resultados reproduzíveis.

**Requisitos de cenário para testar as análises:**
- Parte dos clientes precisa ter **tickets repetidos no mesmo tema em até 30 dias**, para que a pergunta 6 (reincidência) tenha casos reais para medir.
- Também é útil ter alguns casos de repetição **acima de 30 dias** e alguns casos extremos de tempo de resolução, para validar que o filtro de 30 dias funciona e que a diferença entre mediana e média aparece na prática.

---

## 4. Escopo fechado da v0

### Entra na v0
- Dataset fictício de tickets em CSV atendendo aos requisitos da seção 3.
- Script em Python (`pandas` + `sqlite3`) que lê o CSV e grava os tickets em uma tabela SQLite.
- Consultas SQL (e cálculo da mediana em `pandas`) respondendo às **6 perguntas de negócio**, com conferência por amostra.
- Demais entregas de implantação/adoção da v0 previstas no PDI (estimativa de valor, plano de implantação e material curto de treinamento).

### Fica fora da v0 (vai para próximos passos)
- Classificação automática de texto livre de tickets com LLM → **v1**
- Agente em LangGraph para o gestor fazer perguntas em português → **v2**
- Sugestão de resposta citando políticas da Vereda (RAG) → **v3**
- Observabilidade (LangFuse) e defesa contra *prompt injection* → **v4**
- API em produção (FastAPI, Docker, Postgres com pgvector, deploy e MCP) → **v5**
- Qualquer novo indicador, dashboard visual ou integração além das 6 perguntas acima fica registrado como próximo passo, sem ampliar a v0.

---

## 5. Limitações da v0

- **Horas corridas (sem horário comercial):** tanto o tempo mediano de resolução (pergunta 4) quanto os prazos de SLA (pergunta 5) são medidos em horas corridas, sem descontar fins de semana, feriados ou horário comercial.
- **Reincidência subestimada no fim do período:** tickets abertos nos últimos 30 dias antes da data de corte ainda não tiveram tempo de completar a janela de 30 dias para reincidir, então a taxa de reincidência desse período tende a sair subestimada.
