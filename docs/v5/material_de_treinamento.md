# v5 — Material de treinamento (usar o Prumo pela API)

> A Vereda é fictícia. Para atendentes (seções 1 a 4) e gestão (seção 5). Leitura de 10 minutos. A conferência de 3 passos da v3 não mudou.

## 1. O que mudou para você

Antes, o Prumo rodava num terminal. Agora ele tem um endereço na internet e uma página para usar no navegador.

**O que continua igual:** ele sugere, você confere e você envia.

## 2. Primeiro acesso

1. Abra o endereço do Prumo com `/docs` no final. Se ele estava parado, **pode levar cerca de um minuto** para abrir.
2. Clique em **Authorize**, cole a sua chave e confirme.
3. Abra `/sugerir`, clique em **Try it out**, troque o texto de exemplo pela mensagem do cliente e clique em **Execute**.

**A chave é como uma senha.** Não mande por chat nem deixe em print. Se ela vazar, avise a supervisão na hora.

## 3. Como ler a resposta

| `situacao` | O que significa | O que fazer |
|---|---|---|
| `sugestao` | Há uma resposta, com a fonte | Conferir o número **e a condição** na política citada, adaptar e enviar |
| `nao_encontrei` | A regra não está na base | Não responder de memória: consultar a supervisão |
| `nao_usar` | A resposta foi barrada | Pesquisar como antes. O texto não aparece, de propósito |

Outros avisos:

| Aviso | O que fazer |
|---|---|
| Chave ausente ou inválida | Clicar em **Authorize** de novo |
| Limite de uso por minuto | Esperar um minuto |
| Limite de uso do dia | Pesquisar como antes e avisar a supervisão |
| Serviço indisponível | Tentar uma vez mais; se não voltar, pesquisar como antes |

## 4. Dados do cliente

O Prumo esconde CPF, CNPJ, número de cartão e senha com números antes de enviar o texto ao modelo. Quando isso acontece, `dado_pessoal_mascarado` vem como `true`.

**Ele não esconde tudo.** Nome, endereço, e-mail, telefone, CPF escrito por extenso e senha só com letras passam. Por isso:

- Cole só o trecho da dúvida, não a conversa inteira.
- Apague nome, telefone e endereço antes de colar.
- Se o cliente mandou a senha, oriente a trocá-la agora.

**Se você usa o Prumo por um assistente (MCP), o cuidado é maior:** o assistente lê o texto antes da máscara. Apague o dado pessoal **antes** de colar.

## 5. Para a gestão: perguntas sobre os chamados

A rota `/perguntar` usa a chave da gestão. Exemplos: "Quantos tickets de cartão existem?", "Qual tema tem a maior porcentagem fora do SLA?".

- **Continuar o assunto:** copie o número de `conversa` da resposta para o próximo pedido. Se o serviço reiniciar, a conversa se perde, e basta começar outra.
- **Confira o SQL em `consulta`.** Um número errado parece tão certo quanto um correto. Veja se o filtro é o que você pediu: tema, período, situação.
- **"Hoje" é a data dos dados,** 30/11/2026, e não a data de verdade.
- **O que ele não responde:** mediana, texto do chamado, nota de satisfação e qualquer pedido para alterar dados.

## 6. Perguntas frequentes

**Posso confiar numa sugestão com fonte?** A fonte existe, mas a resposta ainda pode trocar uma condição. Confira sempre.

**Por que a mesma chave não abre tudo?** A do atendimento não abre os dados da gestão, e vice-versa. Se uma vazar, o estrago é menor.

**O que eu escrevo fica guardado?** O texto já mascarado e a resposta ficam no registro, para a supervisão conferir reclamações.
