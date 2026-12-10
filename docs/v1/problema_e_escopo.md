# v1 — Documento do Problema e Escopo Fechado (Vereda)

> Decisões validadas pelo David em 10/12/2026. Fica pendente só a escolha do provedor de LLM (seção 4).

## 1. Contexto e dor principal

Na v0, cada ticket já chegava com `tema` e `prioridade` preenchidos. Na prática, quem preenche esses campos é o atendente, lendo a mensagem do cliente na hora da abertura. A v1 ataca essa etapa: a **triagem**.

**Quem sofre hoje:**
- **Atendentes de primeiro nível:** leem cada mensagem para escolher tema, urgência e o tom da resposta. É trabalho repetitivo, feito sob pressão de fila.
- **Gestão de atendimento:** quando a triagem erra, o ticket vai para a fila errada ou com prioridade errada. Isso atrasa a resolução e distorce os indicadores da v0 (SLA por tema, reincidência por tema), que dependem de o tema estar certo.
- **Clientes da Vereda:** um caso urgente (ex.: suspeita de fraude) classificado como baixa prioridade espera mais do que deveria.

**Quanto custa hoje (hipótese, detalhada na estimativa de valor):** tempo de leitura e triagem por ticket, mais o retrabalho de tickets reclassificados. Os números serão estimativas fictícias, marcadas como hipótese.

**Como medir o sucesso da v1:**
- Taxa de acerto do LLM contra um **gabarito de 100 tickets rotulados à mão**, por campo (tema, urgência, sentimento) e por tema.
- Taxa de acerto **separada por fonte do ticket** (público, sintético, escrito pelo David), para o número não sair inflado pelos textos mais fáceis.
- Lista dos erros mais comuns (ex.: "conta" confundido com "pix").
- Comparação de duas versões de prompt no mesmo gabarito, com registro de qual venceu e por quê.
- Resposta em JSON inválida conta como **erro**, não é descartada da conta.

---

## 2. O que o classificador devolve

Para cada ticket, um JSON validado com três campos:

| Campo | Valores permitidos | Observação |
|---|---|---|
| `tema` | `pix`, `cartao`, `conta`, `contestacao_fraude`, `outro` | os 4 temas da v0 + `outro` para o que não se encaixa |
| `urgencia` | `alta`, `media`, `baixa` | mesma escala da `prioridade` da v0 |
| `sentimento` | `negativo`, `neutro`, `positivo` | |

**Decisões sobre os rótulos:**
1. O tema `outro` entra: sem ele, o modelo seria obrigado a forçar um tema errado em mensagens fora do escopo.
2. Ticket com dois assuntos: o gabarito registra **um tema principal** (o que exige ação primeiro). Os casos com dois assuntos ficam marcados para análise de erro.

---

## 3. De onde vêm os textos

Os tickets da v0 (`data/tickets.csv`) **não têm texto**. A v1 usa um conjunto novo de 100 tickets com texto livre, em três fontes (regra do PDI):

| Fonte | Quantidade | Papel |
|---|---|---|
| Conjunto público de atendimento bancário | 40 | linguagem que não foi escrita por nós |
| Sintéticos gerados por IA | 40 | cobrir os 4 temas e os casos de urgência |
| Escritos pelo David | 20 | casos difíceis: erros de digitação, dois assuntos, ironia |

**Ligação com a base da v0: não ligar.** Os 100 tickets da v1 formam um conjunto separado (`data/v1/`). Motivo: se os textos fossem gerados a partir dos campos da v0, o rótulo já estaria "embutido" na geração e o acerto sairia inflado. Ligar a classificação ao banco fica para a v2, quando o agente consulta o SQL.

**Conjunto público: traduzir para o português e rotular nos 4 temas.** Os conjuntos públicos de atendimento bancário conhecidos são em inglês e usam categorias próprias, não os 4 temas da Vereda. Como a Vereda atende em português, os 40 tickets públicos serão traduzidos e rotulados à mão nos temas da Vereda. A licença e o conteúdo do conjunto escolhido serão conferidos antes de usar.

**Regras para o gabarito ser honesto:**
- Os 100 rótulos são feitos pelo David, à mão, **antes** de ver qualquer resposta do LLM.
- Nos sintéticos, o rótulo "pedido" na geração não vale como gabarito: o David revisa cada um.
- O modelo que gera os sintéticos não deve ser o mesmo que classifica.
- Os prompts são escritos e ajustados com alguns exemplos **fora** do gabarito; o gabarito só é usado para medir.

---

## 4. Provedor de LLM

**Pendente: provedor.** Critérios: nível gratuito ou modelo barato no desenvolvimento, suporte a saída estruturada em JSON, teto de ~US$ 10/mês. Preços e limites gratuitos mudam com frequência: serão conferidos no passo de escolha, não neste documento. Modelo melhor só na rodada final de avaliação, se o orçamento permitir.

---

## 5. Escopo fechado da v1

### Entra na v1
- Conjunto de 100 tickets com texto (três fontes) e gabarito rotulado à mão.
- Script em Python que chama o LLM via API e pede a saída em JSON.
- Validação da resposta (campos obrigatórios e valores permitidos).
- Avaliação: acerto por campo, por tema e por fonte; lista dos erros mais comuns.
- Comparação de duas versões de prompt, com o resultado registrado.
- Testes com `pytest` para a leitura e a validação das respostas.
- Demais entregas de cliente: estimativa de valor, plano de implantação, material de treinamento.

### Fica fora da v1 (vai para próximos passos)
- Gravar a classificação no banco da v0 ou recalcular os indicadores da v0 → **v2**
- Agente que responde perguntas do gestor em português → **v2**
- Sugestão de resposta ao cliente com base nas políticas → **v3**
- Registro de custo e latência por chamada (LangFuse) e tickets maliciosos (*prompt injection*) → **v4**
- API, interface ou integração com sistema de tickets → **v5**
- Novos campos de classificação (ex.: produto, canal, motivo detalhado) → registrados como próximo passo.

---

## 6. Limitações conhecidas desde o início

- **Gabarito pequeno:** com 100 tickets, cada erro move a taxa em 1 ponto percentual; em um tema com 15 tickets, um erro move quase 7 pontos. As taxas por tema são indicativas, não precisas.
- **Um único rotulador:** o gabarito reflete o julgamento do David. Urgência e sentimento são subjetivos; um segundo rotulador poderia discordar.
- **Tradução** dos tickets públicos pode deixar o texto mais "limpo" do que o original.
- **Tickets sintéticos** tendem a ser mais fáceis de classificar do que mensagens reais; por isso o acerto é reportado por fonte.
