# v2 — Material de treinamento (perguntas da gestão à base de tickets da Vereda)

> A Vereda é fictícia. Este material é para os supervisores que vão perguntar ao Prumo e para o analista que confere as consultas no piloto. Leitura de 10 minutos.

## 1. O que o Prumo faz por você

Você pergunta em português, no terminal, e o Prumo:

1. escreve uma consulta SQL para a sua pergunta;
2. confere se a consulta só lê dados (se não, ela nem roda);
3. roda a consulta no banco de tickets;
4. responde em uma ou duas frases, **mostrando a consulta usada** e, quando há período, as datas consideradas.

**Ele busca números, não decide nada.** Na avaliação com 30 perguntas, acertou as 30. Essas perguntas foram escritas por quem montou o Prumo, junto com as regras dele: com as suas perguntas, ele vai errar às vezes. O erro mais perigoso é um número com cara de certo (seção 4).

## 2. O que dá para perguntar (e o que não dá)

| Dá para perguntar | Exemplo |
|---|---|
| Contagens com filtros | "Quantos tickets de cartão chegaram por e-mail?" |
| Períodos | "Quantos tickets de Pix chegaram em outubro?" |
| SLA por tema ou prioridade | "Qual a porcentagem de tickets fora do SLA por tema?" |
| Reincidência | "Qual a taxa de reincidência de conta?" |
| Médias de tempo | "Qual o tempo médio de resolução dos tickets de alta prioridade?" |
| Continuações na mesma conversa | "E só os de prioridade alta?" depois de uma pergunta anterior |

| Não dá (o Prumo recusa) | Por quê |
|---|---|
| Apagar, alterar ou criar dados | O Prumo só lê. O guardrail bloqueia e o banco também recusa |
| O texto da reclamação ou o motivo do cliente | O banco só tem tema, canal, prioridade, status e datas |
| Nota de satisfação | Não existe no banco |
| Mediana | O Prumo não calcula mediana; peça ao analista |

## 3. As regras que o Prumo segue

- **"Hoje" é a data da última atualização do banco**, não a data do seu computador. Nos dados de teste, é 30/11/2026. Quando o Prumo escrever "atualmente", leia "até a data da última atualização".
- **"Esta semana" é a semana de calendário, de segunda a domingo.** Se a última atualização caiu numa segunda, "esta semana" tem um dia só. Para os últimos 7 dias, peça "nos últimos 7 dias".
- **SLA por prioridade:** alta 24 horas, média 48, baixa 72. Ticket aberto que ainda está no prazo não entra na conta.
- **Reincidência:** o mesmo cliente abre outro ticket do mesmo tema em até 30 dias. A taxa conta clientes, não tickets.
- **Média de tempo** é puxada por casos extremos; o Prumo avisa.

## 4. Onde o Prumo pode errar (confira com atenção)

| Situação | O que pode acontecer | O que fazer |
|---|---|---|
| Período ambíguo | Você pensou em "últimos 7 dias", ele usou a semana de calendário | Leia as datas na resposta; refaça com o período explícito |
| Palavra que não está nas regras | "Chamados críticos", "clientes insatisfeitos": ele escolhe uma interpretação (por exemplo, prioridade alta) | Veja na consulta qual filtro ele usou |
| Continuação longa | Ele lembra só das 5 últimas perguntas da conversa | Em dúvida, faça a pergunta completa |
| Número plausível e errado | A consulta roda, devolve um número que parece certo, e está errado. O Prumo não percebe sozinho | Se o número vai para uma decisão ou relatório, mande para o analista conferir |
| Número que surpreende | Pode ser um achado ou um erro | Antes de agir, peça a conferência |

## 5. Como ler a consulta (o mínimo)

Você não precisa escrever SQL, mas cinco palavras ajudam a ver se o Prumo entendeu:

| Na consulta | Quer dizer | Exemplo |
|---|---|---|
| `FROM tickets` | de onde vêm os dados | a tabela de tickets |
| `WHERE` | o filtro | `WHERE tema = 'cartao' AND canal = 'email'` |
| `COUNT(*)` | contar linhas | quantos tickets |
| `GROUP BY` | separar por grupo | `GROUP BY tema` = um número por tema |
| `data_abertura >= '2026-10-01'` | filtro de data | a partir de 01/10 |

Pergunta-chave: **o filtro do `WHERE` é o que eu pedi?** Se você pediu "por e-mail" e não há `canal = 'email'`, a resposta está errada.

## 6. Rotina no piloto

**Fase 1 (modo sombra):** você pede ao analista, como hoje. Nada muda para você; o analista compara a resposta dele com a do Prumo.

**Fase 2 (uso direto):**

1. Abra o Prumo no terminal do computador preparado e faça a pergunta, com tema, canal e período explícitos quando importarem.
2. Leia a resposta **e** as datas e o filtro da consulta.
3. Se o número for para uma decisão, um relatório ou outra área, mande a pergunta e a resposta inteira (com a consulta) para o analista conferir antes de usar.
4. Se o Prumo recusar, disser que não conseguiu ou a resposta não servir, peça ao analista como hoje e anote a pergunta na planilha do piloto.
5. Digite `sair` para encerrar. Ao sair, a conversa é apagada: na próxima vez, ele não lembra das perguntas anteriores.

**Para o analista:** confira a consulta, não a frase. Rode a consulta à mão quando o número for para decisão e registre cada diferença como erro do Prumo, interpretação diferente ou erro seu.

## 7. Se der problema

| O que aparece | O que fazer |
|---|---|
| "Não consegui responder" depois de várias tentativas | Peça ao analista; anote a pergunta |
| Recusa de uma pergunta que deveria ser respondida | Reformule uma vez; se recusar de novo, peça ao analista e anote |
| Erro técnico, sem resposta | Peça ao analista e avise o responsável técnico |
| Respostas estranhas várias vezes no mesmo dia | Pare de usar e avise o responsável técnico; pode ser o provedor ou o banco |

## 8. Cuidados com os dados

- A resposta pode trazer identificadores de clientes. Ela fica no computador corporativo; nunca vai para e-mail pessoal, WhatsApp ou prints fora da operação.
- Não pergunte nada que inclua dado pessoal na própria pergunta (nome, CPF, telefone): a pergunta vai para o provedor do modelo.

## 9. Autoteste

1. A última atualização do banco foi numa segunda-feira. Você pergunta "quantos tickets de Pix nesta semana?" e o número parece baixo. Por quê?
2. O Prumo respondeu "Atualmente há 8 tickets abertos". O que "atualmente" quer dizer?
3. Você pediu tickets "por e-mail" e a consulta tem `WHERE tema = 'cartao'`, sem nada sobre canal. A resposta serve?
4. Você vai usar a taxa de reincidência na reunião com a diretoria. O que fazer antes?
5. "Qual a mediana do tempo de resolução?" O que o Prumo faz?

**Respostas:** 1. "Esta semana" é a semana de calendário; se a atualização foi na segunda, a semana tem um dia só de dados. Pergunte "nos últimos 7 dias". 2. Até a data da última atualização do banco, não hoje. 3. Não: o filtro de canal ficou de fora. Refaça a pergunta ou peça ao analista. 4. Mandar a pergunta e a resposta, com a consulta, para o analista conferir. 5. Recusa: o Prumo não calcula mediana. Peça ao analista.
