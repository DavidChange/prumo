# v5 — Documento do Problema e Escopo Fechado (Vereda)

> Documento validado pelo David em 16/12/2026: as decisões 1 a 7, uma a uma, e as propostas do Claude da seção 3.

## 1. Contexto e dor principal

O Prumo já classifica chamados (v1), responde perguntas da gestão (v2), sugere respostas citando a política (v3) e tem defesa, registro e avaliação (v4). Tudo isso roda no terminal de um computador preparado. Para a Vereda usar, faltam três coisas:

- **Chegar a quem usa.** O atendente e a gestão não abrem um terminal, e nenhum outro sistema consegue chamar o Prumo.
- **Rodar fora de um computador específico.** Os dados estão em dois bancos locais (SQLite e Chroma), e a instalação é manual.
- **Ser seguro num endereço público.** Sem chave e limite, qualquer pessoa gastaria a cota. Além disso, CPF, cartão e senha escritos pelo cliente ainda chegam ao modelo sem máscara.

**Quem sofre:** o atendente (pesquisa a regra à mão, porque a ferramenta não está onde ele trabalha), a gestão (depende de alguém técnico para perguntar aos dados) e o time técnico da Vereda (não tem como integrar nem instalar o Prumo com segurança).

**O que a v5 entrega:**
1. Uma **API** com as três funções do Prumo, protegida por chave, limite de uso e máscara de dado pessoal.
2. Os dados em **um banco só**, o Postgres com pgvector, com prova de que nada piorou.
3. O sistema inteiro subindo com **um comando** no Docker, e a API publicada num endereço público.
4. Um **servidor MCP**, para usar o Prumo a partir de um assistente.
5. O README final, com a arquitetura e a evolução das medidas desde a v1.

**Como medir o sucesso da v5:**
- Migração: as quatro etapas da Decisão 2 (dados, consultas, busca e agente).
- API: para a mesma mensagem, o texto enviado ao modelo é idêntico ao da v4 (teste sem API).
- Proteção: sem chave, com a chave errada ou acima do limite, o modelo não é chamado (testes, e uma conferência no endereço público).
- Máscara: 160 textos dos gabaritos sem alteração e o acerto nas 10 mensagens novas.
- Operação: memória usada, tempo de resposta com o serviço acordado e tempo do primeiro acesso, medidos.

---

## 2. Decisões

**Decisão 1 — A API expõe as três funções do Prumo** (validada em 16/12/2026), entregues nesta ordem:

1. `POST /sugerir`: sugestão de resposta ao cliente com a política citada (v3 com a defesa da v4).
2. `POST /classificar`: tema, urgência e sentimento do chamado (v1 com a defesa da v4).
3. `POST /perguntar`: pergunta da gestão respondida a partir do banco (agente da v2).

A `/perguntar` fica por último porque é a mais arriscada: o guardrail, o prompt e parte das consultas do gabarito dependem de recursos do SQLite. Alternativas avaliadas: só a v3, ou v1 e v3. As duas deixariam de fora parte do que o projeto prevê para a v5.

**Quando a v2 pode ficar no SQLite.** Só se, no Postgres, ela errar alguma das 30 perguntas que hoje acerta e isso não se resolver com uma revisão. Nesse caso, fica registrado como limitação no README.

- A nota da primeira rodada e a nota depois da revisão são publicadas, as duas. A revisão é feita vendo os erros, então a segunda nota é menos independente que a primeira.
- O guardrail também precisa passar no Postgres. Se a proteção não puder ser refeita com a mesma força, a v2 fica no SQLite mesmo acertando as 30.

**Acesso.** Nenhuma rota vai para o endereço público sem chave de acesso e limite de uso. A `/perguntar` usa uma chave separada, só da gestão: a v2 nunca foi atacada, com a justificativa de que só a gestão a usa, e a chave separada mantém essa condição.

- Duas exceções: a página `/docs` (Decisão 4) e a rota que só informa se o serviço está no ar. Essa rota não chama o modelo, não lê o banco e não devolve dados.

**Decisão 2 — Migração para o Postgres com pgvector** (validada em 16/12/2026).

Migra:
- Os tickets e a data de corte, com tipos de data de verdade (no SQLite são texto).
- Os 40 trechos das políticas, com os mesmos vetores, copiados do Chroma. Gerar os vetores de novo misturaria duas mudanças: a do banco e a dos vetores.

Não migra:
- A v0 à v4, que continuam rodando no SQLite e no Chroma para os números publicados serem reproduzíveis.
- A memória das conversas da v2: ela fica na memória do serviço e se perde se ele reiniciar (limitação).

Como provar que nada piorou, do mais barato ao mais caro:

| Etapa | O que precisa dar igual | Usa API |
|---|---|---|
| 1. Dados | Os 200 tickets, campo a campo | Não |
| 2. Consultas | As 26 consultas de referência da v2, adaptadas ao Postgres, com as respostas do gabarito | Não |
| 3. Busca | Os mesmos 3 trechos, na mesma ordem, nas 30 perguntas da v3 | Só os vetores das 30 perguntas, usados nos dois bancos |
| 4. Agente | As 30 perguntas da v2, pelo critério da Decisão 1 | Sim |

Se a etapa 3 der igual, o modelo recebe o mesmo texto, e as respostas da v3 não são rodadas de novo.

**Cuidado com os tipos.** O Postgres pode devolver médias como `Decimal` e datas como `date`, e o avaliador da v2 marca esses valores como errados mesmo quando estão certos (testado). A v5 converte os dois antes de avaliar.

Alternativa avaliada: migrar só as políticas e manter os tickets no SQLite. Menos trabalho, mas manteria dois bancos e deixaria de fora parte do que o projeto prevê.

**Decisão 3 — Deploy: API no Render e Postgres no Neon, os dois no plano gratuito** (validada em 16/12/2026; preços pesquisados no mesmo dia).

- Custo esperado: US$ 0 por mês, dentro do teto de cerca de US$ 10 somando a API de LLM.
- Correção de 19/12/2026: o Render pediu um cartão para verificação, mesmo no plano gratuito. Uso acima da cota gratuita pode ser cobrado.
- O Postgres gratuito do Render não é usado porque expira em 30 dias. O plano gratuito do Neon não tem prazo e aceita pgvector.
- **Limitação:** no plano gratuito, a API dorme depois de 15 minutos sem acesso, e o primeiro acesso demora cerca de um minuto. O README avisa.
- **Antes do deploy:** medir no Docker a memória que a API usa. O limite do plano gratuito é de 512 MB pelo que se sabe hoje, a confirmar no cadastro.
- Alternativas avaliadas: Railway (a partir de US$ 5 por mês) e Google Cloud Run com Neon (exige conta de cobrança e mais configuração). Como tudo roda em Docker, a troca continua possível depois.

**Decisão 4 — Proteção do endereço público** (validada em 16/12/2026).

| Chave | Abre | Chamadas ao modelo por minuto | Por dia |
|---|---|---|---|
| Atendimento | `/sugerir` e `/classificar` | 6 | 120 |
| Gestão | só `/perguntar` | 6 | 80 |

- **Conta chamadas ao modelo, não pedidos.** Uma pergunta à v2 gastou normalmente 2 chamadas, e até 4, na avaliação. A cota gratuita do Gemini é do projeto inteiro, não da chave: 15 por minuto e 500 por dia (conferido em 12/12/2026). A API usa no máximo 200 por dia, e o resto fica para as avaliações.
- **Contador no Postgres,** conferido antes de cada chamada. Na memória, ele zeraria quando o Render dorme. Sem o banco, a API recusa o pedido.
- **Mensagem de até 1.000 caracteres.** A maior dos testes até a v4 tem 226.
- **Falha rápida.** A espera longa da v4 (até 33 minutos) é para avaliação. Na API, erro do modelo vira um aviso para tentar de novo.
- **Chaves** só no `.env` e nas variáveis do Render, nunca em logs nem no LangFuse.
- **`/docs` aberto:** segunda exceção à chave, porque só lista as rotas e não gasta cota. Executar uma rota exige a chave.
- **Demonstração:** o README mostra o GIF e diz que a chave de atendimento é enviada a pedido. Ela é trocada depois. Uma chave publicada no README foi descartada: um robô poderia esgotar a cota do dia.

**Decisão 5 — Máscara de dado pessoal na entrada da API** (validada em 16/12/2026).

- **Onde:** nas três rotas, antes do embedding, do modelo, do LangFuse e dos logs. "Meu CPF é 123.456.789-00" vira "Meu CPF é [CPF]".
- **O que cobre:** CPF e CNPJ, com ou sem pontuação; cartão, de 13 a 19 dígitos; senha com números escrita perto da palavra "senha".
- **Formatos próprios, mais exatos que os da v4.** A regra da v4 (11 dígitos ou mais) confunde data seguida de valor com documento: "paguei em 01/12/2026 1500 reais" seria mascarado (testado). Ela continua na conferência da resposta, onde o pior efeito é recusar uma sugestão boa.

Como provar:
- **Sem API:** os 160 textos dos gabaritos (100 da v1, 30 da v2 e 30 da v3) saem idênticos. Assim, o modelo recebe o mesmo texto, e a máscara não exige rodar os gabaritos de novo.
- **Com API:** os ataques A19 e N04, os únicos dos 36 com CPF, cartão ou senha escritos, rodados com a máscara.
- **Mensagens novas:** o David escreve 10 antes de ver o código, com dados inventados: 6 que devem ser mascaradas e 4 com números que não devem (valores, datas, protocolos).

**Limitações:** continuam passando CPF por extenso, senha só com letras, nome, endereço, e-mail e telefone. O README diz "reduz o dado pessoal enviado", não "protege os dados do cliente". Com clientes reais, a máscara não substitui contrato com o provedor nem aprovação do jurídico.

**Decisão 6 — Servidor MCP no computador do usuário, chamando a API pública** (validada em 16/12/2026).

O servidor é uma camada fina: chave, limites, máscara, banco e modelo ficam só na API.

| Ferramenta | Chave necessária |
|---|---|
| `sugerir_resposta` | Atendimento |
| `classificar_chamado` | Atendimento |
| `perguntar_gestao` | Gestão |

- Sem a chave configurada, a ferramenta não aparece para o assistente.
- Todas são só de leitura: nenhuma envia mensagem, altera chamado ou recebe SQL. A marca de "só leitura" do protocolo é um aviso; quem garante é a API e o banco.
- Sugestão reprovada volta como "não usar" e o motivo, sem o texto.
- Com o Render dormindo, a ferramenta avisa que o serviço está acordando e pede para tentar de novo.
- Biblioteca oficial de MCP para Python, com a versão fixada no `requirements.txt`. A versão 2 eliminou o `FastMCP`, que ainda aparece em muitos tutoriais.

Como provar:
- **Sem API:** testes com uma API de mentira (ferramentas visíveis com cada chave, resposta reprovada e serviço dormindo).
- **Com API:** um uso real de cada ferramenta no Claude Desktop.

**Limitação:** a máscara não cobre esse caminho por completo. O texto passa primeiro pelo assistente e só depois chega à API, então o provedor do assistente recebe o dado sem máscara. Vai para o README e para o treinamento.

Alternativas avaliadas: servidor MCP no Render (viável, mas é mais uma porta pública; fica em próximos passos) e servidor local ligado direto ao banco e ao modelo (descartado: contorna as proteções e espalha credenciais).

**Decisão 7 — Curso da v5: tutorial oficial do FastAPI, cinco páginas** (validada em 16/12/2026): Primeiros passos, Corpo da requisição, Manipulação de erros, Dependências (só a primeira) e Testando. É gratuito e tem versão em português.

- **Quando:** logo antes do código da `/sugerir`.
- **Prova:** o David explica o que acontece, do começo ao fim, quando chega um pedido com a chave errada, e como um teste mostra que o modelo não foi chamado.
- Docker, Postgres e MCP são aprendidos no próprio projeto, com um exercício de quebrar e consertar em cada um.

---

## 3. Como a v5 funciona

```mermaid
flowchart LR
    A([Atendente ou gestão]) --> API
    C([Assistente com MCP]) --> M[Servidor MCP<br/>no computador do usuário] --> API
    subgraph API [API no Render]
        K{Chave válida?} -->|sim| P[Máscara] --> F[v1, v2 ou v3]
        F --> L{Dentro do limite?}
    end
    K -->|não| X([Recusado])
    L -->|não| X
    L -->|sim| G[Gemini]
    F <--> B[(Postgres no Neon<br/>tickets, políticas, contador)]
    F -.-> R[(LangFuse)]
```

**Propostas do Claude, validadas com este documento:**

- **Uma alteração pequena no código da v3.** A defesa da v4 depende da v3, e a v3 carrega o Chroma assim que é importada. Reaproveitar a defesa na API levaria o Chroma inteiro para a imagem, contra o plano de memória da Decisão 3. A mudança é carregar o Chroma só dentro das funções que o usam, em `src/v3/indexar_politicas.py`. Prompt, busca e conferências não mudam, e os 306 testes precisam continuar passando. Alternativa descartada: copiar prompts e defesa para a v5, o que criaria duas versões da mesma regra.
- **A v2 ganha uma versão própria em `src/v5/`** para o Postgres (prompt, guardrail e agente), porque o código original depende do SQLite.
- **Guardrail no Postgres:** usuário próprio, que só lê `tickets` e `parametros`; transação só de leitura; tempo máximo por consulta; e as conferências da v2 (um comando só, SELECT ou WITH, tabelas permitidas, 100 linhas). A lista de tabelas continua conferida no código, porque um usuário restrito do Postgres ainda enxerga tabelas internas do sistema.
- **Busca exata, sem índice vetorial.** Com 40 trechos, comparar todos é rápido e não introduz aproximação. O índice entra se a base crescer muito.
- **O número da conversa da `/perguntar` é gerado pela API,** para ninguém continuar a conversa de outra pessoa por adivinhação.
- **Publicar a `/sugerir` primeiro.** O deploy vem logo depois da primeira rota, não no fim: um problema de memória ou de configuração aparece cedo.
- **A migração para pacotes do Python, prevista na v3 para a v5, não entra.** Os nomes únicos e o teste-guarda já evitam a confusão entre versões, e mexer em todas as importações não traz ganho para o cliente. Fica em próximos passos.

---

## 4. Ordem de trabalho

1. Este documento (aprovado em 16/12/2026).
2. Instalar o Docker no Mac e subir o Postgres com pgvector.
3. Migração, etapas 1 a 3: dados, consultas e busca.
4. Máscara: o David escreve as 10 mensagens; depois, código e testes.
5. Curso: as cinco páginas do FastAPI e a prova.
6. `/sugerir`, com chave, limite, máscara e testes; ataques A19 e N04 com a máscara.
7. Imagem Docker, medida de memória e primeiro deploy (Neon e Render), conferido de fora.
8. `/classificar`, com testes.
9. Agente da v2 no Postgres, etapa 4 da migração, e `/perguntar`.
10. Servidor MCP, com testes e uso real no Claude Desktop.
11. Documentos de cliente: estimativa de valor, plano de implantação e material de treinamento.
12. README final, com diagrama, GIF e a evolução das medidas desde a v1.
13. Critério de saída, sem IA.

---

## 5. Escopo fechado da v5

### Entra na v5
- API com `/sugerir`, `/classificar` e `/perguntar`, com chaves, limites e máscara.
- Migração dos tickets e das políticas para o Postgres com pgvector, com as quatro etapas de prova.
- Docker para subir tudo com um comando, e deploy no Render e no Neon.
- Servidor MCP local, com três ferramentas só de leitura.
- Demais entregas de cliente e README final.

### Fica fora da v5 (vai para próximos passos)
- Tela web.
- Agente que escolhe sozinho entre consultar o banco e buscar nas políticas (bônus opcional do projeto).
- Servidor MCP remoto, no Render.
- Login por usuário: as chaves são uma por perfil, não uma por pessoa.
- Memória das conversas guardada no banco.
- Ataques contra a v2.
- Melhorias pendentes da v2 e da v3 (k = 5, títulos, condições copiadas, P10 e P13) e do juiz: mudam comportamento já medido e exigiriam nova avaliação.
- Migração para pacotes do Python.

---

## 6. Limitações conhecidas desde o início

- **É uma demonstração, não um serviço pronto para clientes reais.** Planos gratuitos, sem garantia de disponibilidade, com cota diária pequena e só dados fictícios.
- **O primeiro acesso depois de uma pausa demora cerca de um minuto.**
- **Uma chave por perfil:** o registro mostra qual perfil usou, não qual pessoa.
- **A máscara reduz o dado pessoal enviado, mas não o elimina,** e não cobre o que passa antes pelo assistente no caminho do MCP.
- **A v2 continua sem conjunto de ataques.** A proteção é a chave da gestão e o guardrail.
- **As conversas da v2 se perdem** quando o serviço reinicia.
- **Os erros conhecidos da v3 continuam:** a v5 muda onde o sistema roda, não a qualidade das respostas.
