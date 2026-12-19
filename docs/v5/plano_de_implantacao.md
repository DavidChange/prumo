# v5 — Plano de implantação (Vereda)

> A Vereda é fictícia. Este plano mostra como a API entraria numa operação real e o que falta para isso. O que está no ar hoje é uma **demonstração**, em planos gratuitos e só com dados fictícios.

## 1. O que será implantado

- **API** com `/sugerir`, `/classificar` e `/perguntar`.
- **Postgres** com os chamados, as políticas e o contador de uso.
- **Servidor MCP**, opcional, para quem usa um assistente.

**O que não muda:** o atendente confere e envia. A API não fala com o cliente.

## 2. Pessoas envolvidas

| Papel | Responsabilidade |
|---|---|
| Gerente de atendimento (patrocinador) | Decidir a passagem entre as fases |
| Encarregado de dados (LGPD) | Aprovar provedores, contratos, máscara e prazo de guarda |
| Segurança da informação | Guardar e trocar as chaves; testar a API por fora |
| Time do sistema de chamados | Chamar a API a partir da tela do atendente |
| Responsável técnico | Publicar versões, acompanhar custo e erros |

## 3. Antes de usar com clientes reais

1. **Provedor pago e contrato.** No nível gratuito, o Google usa os dados enviados.
2. **A máscara não basta.** Ela cobre CPF, CNPJ, cartão e senha com números. Nome, endereço, e-mail, telefone e CPF por extenso ainda passam. O jurídico precisa aprovar o que sobra.
3. **Login por pessoa.** Hoje há uma chave por perfil: o registro mostra o perfil, não quem usou.
4. **Hospedagem sem pausa.** No plano gratuito, o primeiro acesso demora cerca de um minuto.
5. **Cópia de segurança do banco,** com restauração testada.
6. **Ataques contra a v2,** se alguém além da gestão for usar a `/perguntar`.
7. **MCP só com assistente aprovado.** Nesse caminho, o texto chega ao provedor do assistente antes da máscara.

## 4. Fases

### Fase 0 — Preparação (2 a 3 semanas)
- Itens 1 a 5 da seção 3.
- Trocar as políticas fictícias pelas reais e montar um gabarito com perguntas reais.
- Rodar as quatro etapas da prova de migração com os dados da Vereda.

### Fase 1 — Piloto sem integração (4 semanas)
- 5 atendentes usam a API pela página `/docs`, só em casos já encerrados nas duas primeiras semanas.
- Medir o tempo por pergunta, as respostas "não usar" e os erros.

### Fase 2 — Integração (4 a 6 semanas)
- A tela do atendente chama a API e mostra a sugestão com a fonte. **Nunca envia sozinha.**
- Se a API não responder em 10 segundos, a tela segue sem a sugestão.

### Fase 3 — Decisão
- Ampliar, ajustar ou parar, com os critérios abaixo.

## 5. Critérios de sucesso

| Critério | Meta |
|---|---|
| Respostas certas em perguntas reais (gabarito da supervisão) | 85% ou mais |
| Dado coberto pela máscara que chegou ao modelo, numa amostra lida | nenhum |
| Pedidos com erro ou sem resposta em 10 segundos | menos de 2% |
| Tempo por pergunta com o Prumo | pelo menos 2 minutos menor |

## 6. Como publicar uma versão

1. Os testes passam, e a suíte da v4 roda se um prompt, a busca ou o modelo mudou.
2. Subir no Docker e rodar `src/v5/conferir_api.py` no endereço local.
3. Publicar e rodar a mesma conferência no endereço público.
4. **Se algo falhar, voltar para a versão anterior primeiro e investigar depois.**

## 7. Riscos e respostas

| Risco | Resposta |
|---|---|
| Uma chave vaza | Trocar a variável no serviço e reiniciar. O limite diário segura o gasto até lá |
| Alguém esgota a cota do dia | Cada perfil tem o seu limite; um não derruba o outro |
| O banco cai | A API recusa os pedidos, sem chamar o modelo sem controle |
| O modelo cai | Aviso na hora; o atendente pesquisa como hoje |
| Uma consulta da gestão pesa no banco | 5 segundos e 100 linhas, com um usuário que só lê duas tabelas |
| Uma política muda e a base não | Dono definido para a base; a data da política aparece no processo de revisão |

## 8. O que fazer se uma chave vazar

1. Gerar uma chave nova e trocar no serviço no mesmo dia.
2. Avisar quem usa aquele perfil.
3. Conferir no registro o que foi pedido com a chave antiga.
4. Se houver dado pessoal, avisar a segurança e o encarregado de dados.
