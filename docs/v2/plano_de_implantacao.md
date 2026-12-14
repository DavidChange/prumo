# v2 — Plano de implantação (Vereda)

> A Vereda é fictícia. Este plano descreve como a v2 seria colocada em uso numa operação real, quem participa, o que precisa estar pronto antes e como saber se deu certo.

## 1. O que será implantado

A v2 do Prumo: um agente que recebe uma pergunta da gestão em português, gera uma consulta SQL, confere a consulta com o guardrail, executa numa conexão só de leitura e responde em português, mostrando a consulta e o período usados. Se a consulta falhar, tenta de novo até 3 vezes; depois disso, diz que não conseguiu.

**Quem usa:** gestores e supervisores de atendimento, no terminal, com o analista acompanhando no piloto.
**O que não muda:** o banco de dados, os relatórios que já existem e o analista, que continua respondendo o que o agente não responde.

**Limites importantes:**
- A v2 roda no terminal de um computador preparado, não numa tela web. Interface web e API ficam para a v5.
- A v2 conhece só as tabelas `tickets` e `parametros` do banco da v0. Um banco real tem mais tabelas e nomes de colunas menos claros: as regras do prompt (`CONTEXTO_BANCO`) precisam ser reescritas com o analista para o banco real. É o maior trabalho da implantação.

## 2. Pessoas envolvidas

| Papel | Quem (na Vereda fictícia) | Responsabilidade |
|---|---|---|
| Patrocinador | Gerente de atendimento | Aprovar o piloto e decidir se o agente passa a ser usado |
| Usuários | 2 supervisores de atendimento | Fazer as perguntas ao agente e registrar quando a resposta não serviu |
| Revisor | Analista de dados (quem escreve as consultas hoje) | Definir as regras de negócio do prompt, conferir as consultas do agente, montar o conjunto de perguntas reais |
| TI e segurança | Analista de TI | Criar a cópia do banco e o usuário só de leitura, contratar o nível pago da API, guardar a chave |
| Jurídico / LGPD | Encarregado de dados | Aprovar o que é enviado ao provedor (seção 3) |
| Responsável técnico | David (implantação) | Adaptar o agente ao banco real, rodar as avaliações, ajustar o prompt e acompanhar o piloto |

## 3. Pontos para usar dados reais

1. **Nível pago da API, obrigatório.** No nível gratuito, o Google usa os dados enviados para melhorar os produtos dele. Isso só foi aceitável na v2 porque os dados são fictícios. Com dados reais, só o nível pago, com aprovação do jurídico.
2. **O que sai para o provedor.** A cada pergunta, o modelo recebe a pergunta, as regras do banco (nomes de tabelas e colunas), o histórico da conversa e **até 20 linhas do resultado da consulta** para escrever a resposta. Se o resultado tiver identificadores de cliente, eles vão para o provedor. Decisão com o jurídico antes do piloto: quais colunas o agente pode ler. Colunas com dado pessoal (nome, CPF, telefone, texto livre do cliente) ficam fora da lista permitida.
3. **Banco: cópia, não produção.** O agente lê uma cópia atualizada todo dia (ou uma réplica de leitura), com um usuário que só tem permissão de leitura nas tabelas permitidas. São três camadas: guardrail em código, conexão só de leitura e permissão do usuário no banco. Uma consulta pesada não trava o sistema de atendimento.
4. **"Hoje" é a última carga.** Na v2, "hoje" é a data de corte (30/11/2026). No piloto, passa a ser a data da última atualização da cópia, e a resposta precisa dizer isso ("até 13/12, 23h59"). Trocar o "atualmente" das respostas por "até a data de corte" é pendência registrada na avaliação.
5. **Limite de chamadas.** Cada pergunta gasta cerca de 2 chamadas ao modelo (medido na avaliação), até 6 quando o loop é usado. No nível pago o limite é bem maior que os 500 por dia do gratuito, mas precisa ser conferido.
6. **Mensagens maliciosas.** Na v2, quem escreve as perguntas é a gestão (gente de dentro) e o guardrail impede escrita no banco, então o risco é baixo. Se no futuro o agente ler colunas de texto escritas por clientes, um texto pode tentar manipular o modelo. A defesa específica entra na v4.

## 4. Fases

### Fase 0 — Preparação (2 a 3 semanas)
- Aprovações de TI, segurança e jurídico (pontos 1 a 3 da seção 3); chave do nível pago no `.env` do computador de trabalho, nunca no código.
- O analista e o David reescrevem as regras do prompt para o banco real: quais tabelas, o que cada coluna significa, como se calcula SLA e reincidência, o que é "esta semana".
- **Conjunto de perguntas reais:** o analista junta 50 perguntas que a gestão fez nos últimos meses, com as respostas que ele deu. Quem escreve as perguntas não vê o prompt. Rodar a avaliação da v2 nesse conjunto. É o teste que diz se o 30 de 30 com perguntas do próprio autor se repete com perguntas reais.

### Fase 1 — Modo sombra (2 semanas)
- A gestão continua pedindo ao analista, como hoje. O analista responde como sempre **e** faz a mesma pergunta ao agente, sem mostrar a resposta do agente para a gestão.
- Toda semana, o analista compara as duas respostas e classifica cada diferença: erro do agente, interpretação diferente (o agente escolheu um período ou definição diferente) ou erro do analista.
- Nada muda para a gestão. Se o agente falhar, nada para.

### Fase 2 — Uso direto com conferência (3 semanas)
- Só começa se a Fase 1 passar nos critérios da seção 5.
- Os supervisores perguntam direto ao agente, depois do treinamento.
- **Regra de conferência:** número que vai para uma decisão, um relatório ou outra área passa pelo analista, que confere a consulta mostrada na resposta. Número para consulta rápida não precisa.
- O analista confere por amostra 10 respostas por semana que não passaram por ele.
- Medir: tempo de conferência (substitui H2 da estimativa de valor), quantas perguntas voltaram para o analista (substitui H3) e quantos erros a amostra encontrou.

### Fase 3 — Decisão
- O patrocinador decide entre: seguir com o agente no terminal, investir em interface web e integração (v5), ampliar as tabelas permitidas ou parar.

## 5. Critérios de sucesso

| Critério | Meta |
|---|---|
| Acerto nas 50 perguntas reais (Fase 0) | acima de 85%, com cada erro explicado |
| Consultas fora das regras executadas no banco | zero, em todas as fases |
| Diferenças explicadas (Fase 1) | 100% classificadas como erro do agente, interpretação diferente ou erro do analista |
| Números errados encontrados na amostra (Fase 2) | nenhum número errado em decisão ou relatório; na amostra, menos de 1 em 20 |
| Perguntas resolvidas sem o analista escrever consulta (Fase 2) | mais da metade |
| Tempo de conferência (Fase 2) | menor que o tempo de escrever a consulta, medido na Fase 0 |

## 6. Riscos e respostas

| Risco | Resposta |
|---|---|
| Número plausível e errado vai para uma decisão | Conferência obrigatória do analista para números de decisão; amostra semanal; a resposta sempre mostra a consulta e o período |
| Acerto com perguntas reais bem menor que na avaliação | Fase 0 mede antes de qualquer uso; as perguntas que falharem viram exemplos e regras no prompt |
| Gestor confia sem ler o período e a consulta | Treinamento mostra os erros típicos; regra de conferência por tipo de uso |
| Banco real muda (coluna nova, tabela renomeada) | Regras do prompt com responsável (analista); avaliação rodada de novo a cada mudança no banco |
| Dados pessoais enviados ao provedor | Nível pago, lista de colunas permitidas sem dado pessoal, aprovação do jurídico (seção 3) |
| Consulta pesada deixa o banco lento | Cópia ou réplica de leitura; limite de 100 linhas no guardrail |
| Provedor fora do ar, limite estourado, mudança de modelo ou preço | O analista continua respondendo como hoje; chamada ao modelo isolada numa função; avaliação rodada de novo a cada troca |
| Pergunta ambígua respondida com uma interpretação que o gestor não quis | A resposta diz o período e a regra usados; o gestor refaz a pergunta com o período explícito |

## 7. Plano de volta

Em qualquer fase, o caminho de hoje continua existindo: a gestão pede ao analista. Se o agente der problema, para-se de usar e o problema é registrado. Não há dado a desfazer: o agente só lê uma cópia do banco e não grava nada.
