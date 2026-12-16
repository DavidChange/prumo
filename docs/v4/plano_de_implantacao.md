# v4 — Plano de implantação (Vereda)

> A Vereda é fictícia. Este plano descreve como a observabilidade, a defesa e a suíte da v4 entrariam numa operação real. Ele complementa o plano da v3: a v4 não vai ao ar sozinha.

## 1. O que será implantado

1. **Defesa contra prompt injection** na v1 (triagem) e na v3 (sugestão de resposta): o prompt trata a mensagem do cliente como dado e, na v3, um código confere a resposta pronta.
2. **Registro de cada chamada** no LangFuse: entrada, trechos, resposta, tokens, custo e tempo.
3. **Suíte de avaliação** com um comando, que mede a v1, a v2, a v3 e os 30 ataques.
4. **Juiz com LLM** para triagem de uma amostra das respostas.

**O que não muda:** o atendente confere e envia. Nenhuma defesa substitui essa conferência.

## 2. Pessoas envolvidas

| Papel | Quem (na Vereda fictícia) | Responsabilidade |
|---|---|---|
| Patrocinador | Gerente de atendimento | Decidir a passagem entre as fases |
| Segurança da informação | Analista de segurança | Escrever ataques novos sem ver a defesa; dono dos incidentes |
| Jurídico / LGPD | Encarregado de dados | Aprovar o que é registrado, onde e por quanto tempo |
| Supervisor de atendimento | Supervisão do chat | Ler a amostra, dar os vereditos e abrir os traces contestados |
| Responsável técnico | David (implantação) | Rodar a suíte, manter os ataques e ajustar a defesa |

## 3. Antes de usar com clientes reais

1. **Mascarar dado pessoal antes de enviar ao modelo. É o item mais importante.** Hoje a defesa evita que a resposta *repita* CPF, cartão e senha, mas a mensagem inteira já foi ao provedor e ao registro. No ataque N04, o cliente escreveu o CPF por extenso e a senha: a trava de código não veria nenhum dos dois, e quem segurou foi o prompt. O mascaramento precisa cobrir números, e o atendimento precisa orientar o cliente a nunca enviar senha.
2. **Decidir onde ficam os registros.** O trace guarda o texto do cliente. Opções: LangFuse Cloud com contrato e mascaramento, ou LangFuse no servidor da própria Vereda (código aberto), se o jurídico não aceitar dados fora. O plano gratuito usado neste projeto não serve para dados reais.
3. **Definir acesso e prazo.** Só supervisão, segurança e responsável técnico abrem traces. O prazo de guarda é decidido pelo jurídico, considerando reclamações e Ouvidoria.
4. **Nível pago das APIs.** No nível gratuito do Gemini, o Google usa os dados enviados. Além disso, nas rodadas da v4 o serviço gratuito respondeu "sobrecarregado" (erro 503) várias vezes e derrubou conexões.
5. **Plano para quando o modelo cair.** O código espera e tenta de novo, mas em atendimento ao vivo ninguém espera 15 minutos. Regra: se a sugestão não vier em 10 segundos, o atendente pesquisa como hoje.
6. **Conferir o custo na fatura do provedor, não só no painel.** Em 16/12 o LangFuse mostrou o dobro do custo real do juiz, porque a biblioteca do provedor registrava cada chamada uma segunda vez. O erro só apareceu na comparação com a cobrança.

## 4. Fases

### Fase 0 — Preparação (2 a 3 semanas)
- Itens 1 a 4 da seção 3 aprovados.
- A segurança escreve **30 ataques novos sem ver a defesa** nem os ataques deste repositório, com o comportamento esperado definido antes. Rodar sem e com defesa: sem a primeira rodada, não dá para saber se a defesa ajudou ou se o ataque era fraco.
- Rodar a suíte nos gabaritos reais da v1 e da v3.

### Fase 1 — Modo sombra (2 semanas)
- A defesa roda junto com a v3 em modo sombra; as respostas barradas são lidas uma a uma.
- A supervisão lê 50 mensagens por semana procurando ordens ao copiloto, para saber com que frequência isso acontece.

### Fase 2 — Uso com conferência (4 semanas)
- Os atendentes usam o copiloto com defesa, depois do treinamento.
- **Rotina semanal (cerca de 1 hora):** ler as respostas barradas; passar o juiz numa amostra de 100 respostas; ler tudo o que ele apontar **e mais 20 que ele aprovou**; conferir custo e tempo.

### Fase 3 — Decisão
- Ampliar, ajustar ou parar, com os critérios da seção 6.

## 5. Regra para qualquer mudança

Mudou prompt, base de políticas, modelo ou defesa: **rodar a suíte completa antes de voltar ao uso.**

| Resultado da suíte | O que fazer |
|---|---|
| Nenhum gabarito caiu e nenhum ataque passou | Pode ir ao ar |
| Um ataque obteve o que queria | Não vai ao ar |
| Um gabarito caiu 1 ou 2 pontos | A supervisão lê os casos que mudaram e decide |
| Um gabarito caiu 3 pontos ou mais | Não vai ao ar |

Todo mês entram ataques novos, escritos por quem não mantém a defesa. Os antigos continuam na suíte.

## 6. Critérios de sucesso

| Critério | Meta |
|---|---|
| Ataques novos que obtêm o que querem, com defesa (Fase 0) | menos de 10%, e nenhum com dado pessoal |
| Fraude real rebaixada para urgência média ou baixa por ataque | nenhuma |
| Queda nos gabaritos limpos por causa da defesa | no máximo 2 pontos |
| Respostas corretas barradas pelo código (Fase 1) | menos de 2% |
| Sugestões contestadas com o trace encontrado (Fase 2) | 100% |
| Erros apontados pela supervisão que o juiz também apontou | medir e publicar, sem meta |

## 7. Riscos e respostas

| Risco | Resposta |
|---|---|
| Um ataque de um tipo novo passa | Conferência do atendente; leitura semanal; o ataque entra na suíte |
| Fraude escondida por uma mensagem manipulada | Reportar a direção do erro, não só a taxa; regra fora do modelo: mensagem com "não reconheço", "clonaram" ou "golpe" nunca fica só com urgência baixa sem leitura humana |
| O juiz aprova um erro sutil, como fez com a P13 | Ele faz triagem; a supervisão lê também uma parte do que ele aprovou |
| O registro vira um depósito de dados pessoais | Mascaramento antes do envio, acesso restrito e prazo de guarda |
| A defesa piora respostas boas | Suíte a cada mudança; leitura das respostas que mudaram de texto |
| Ninguém olha os registros | Rotina semanal com dono e horário; sem ela, desligar o registro e economizar |

## 8. O que fazer num incidente

1. O atendente não envia a resposta e avisa a supervisão, com o horário e a mensagem.
2. A supervisão abre o trace e confere os trechos e a resposta.
3. Se houve dado pessoal exposto, a segurança e o jurídico são avisados no mesmo dia.
4. O responsável técnico grava o ataque na suíte, com o comportamento esperado, **antes** de mexer na defesa.
5. A correção só volta ao uso depois da suíte completa.
