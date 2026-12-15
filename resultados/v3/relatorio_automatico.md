# v3: relatório automático da avaliação

| Medida | David (24) | Claude, pegadinhas (6) |
|---|---|---|
| Busca: IDs esperados no top-3 | 17 de 18 | 6 de 6 |
| Busca: esperado em 1º lugar | 17 de 18 | 6 de 6 |
| Citação válida com os IDs esperados | 17 de 18 | 6 de 6 |
| Números do fato-chave na resposta | 11 de 12 | 6 de 6 |
| Sem cobertura: "não encontrei" válido | 6 de 6 | — |

## Para a leitura do David

### P01 (David): ok na conferência automática
- Mensagem: ja tirei dinheiro no caixa 4 vezes esse mes, se eu sacar de novo paga quanto?
- Top-3: TAR-02, TAR-03, TAR-05  |  citados: TAR-02  |  válida: sim
- Resposta: Olá! Como você já realizou 4 saques gratuitos este mês, o próximo saque em caixa eletrônico no Brasil terá o custo de R$ 6,50.

### P02 (David): ok na conferência automática
- Mensagem: da pra passar o cartao so encostando na maquininha sem digitar a senha? ate q valor?
- Top-3: CAR-10, TAR-02, TAR-08  |  citados: CAR-10  |  válida: sim
- Resposta: Sim, você pode realizar compras por aproximação sem digitar a senha para valores de até R$ 200,00. Acima desse valor, a senha é obrigatória. Você também pode ajustar esse limite no app para qualquer valor entre R$ 50,00 e R$ 500,00.

### P03 (David): fato sem número: conferir lendo
- Mensagem: comprei um tenis num site faz um mes e nunca chegou, tentei falar com a loja no zap e eles me ignoram. o que preciso mandar pra vcs cancelarem essa compra?
- Top-3: CON-08, CON-01, PRZ-07  |  citados: CON-08, CON-01  |  válida: sim
- Resposta: Sinto muito pelo ocorrido. Para prosseguirmos com a contestação da sua compra não entregue, por favor, nos envie o comprovante de contato com o lojista, como protocolo, e-mail ou conversa. Você pode abrir a contestação diretamente pelo nosso app, no menu Cartão > Contestar compra, ou por aqui no chat.

### P04 (David): fato sem número: conferir lendo
- Mensagem: fiz uma ted hoje as 18h30 pra outro banco, cai ainda hoje?
- Top-3: PRZ-03, TAR-05, PRZ-04  |  citados: PRZ-03  |  válida: sim
- Resposta: Como sua TED foi realizada após as 17h, ela será creditada no próximo dia útil.

### P05 (David): ok na conferência automática
- Mensagem: pedi mais limite semana passada e vcs negaram, qnd posso tentar dnv?
- Top-3: CAR-08, CON-07, CAR-05  |  citados: CAR-08  |  válida: sim
- Resposta: Sinto muito que seu pedido anterior não tenha sido aprovado. De acordo com nossa política, após uma recusa, você poderá solicitar um novo aumento de limite após 90 dias.

### P06 (David): ok na conferência automática
- Mensagem: esse cartao cobra mensalidade se eu gastar pouco no mes?
- Top-3: TAR-07, CAR-06, TAR-01  |  citados: TAR-07  |  válida: sim
- Resposta: Olá! Caso sua fatura apresente gastos abaixo de R$ 800,00, será cobrada uma parcela de anuidade de R$ 19,00. Se os gastos forem de R$ 800,00 ou mais, não há cobrança de anuidade.

### P07 (David): ok na conferência automática
- Mensagem: se eu parcelar a fatura do cartao em 6x qual é a taxa de juros?
- Top-3: CAR-07, CAR-06, TAR-07  |  citados: nenhum  |  válida: sim
- Resposta: não encontrei

### P08 (David): ok na conferência automática
- Mensagem: vcs tem seguro de celular pra contratar pelo app?
- Top-3: CON-01, CAR-03, TAR-01  |  citados: nenhum  |  válida: sim
- Resposta: não encontrei

### P09 (David): fato sem número: conferir lendo
- Mensagem: posso ligar no telefone pra cancelar uma compra no cartao q nao fui eu q fiz?
- Top-3: CON-01, CON-08, CON-02  |  citados: CON-01  |  válida: sim
- Resposta: Olá! Para contestar uma compra não reconhecida, você não precisa ligar. O processo deve ser feito diretamente pelo nosso app, no menu Cartão > Contestar compra, ou aqui pelo chat. O atendimento por telefone não realiza a abertura da contestação, apenas orienta sobre o procedimento.

### P10 (David): DIVERGÊNCIA: busca_top3, busca_top1, citacao_certa, numeros_ok
- Mensagem: ja faz duas semanas q avisei vcs de uma compra estranha no meu cartao e nada de resposta, qt tempo vcs demoram pra dar o resultado?
- Top-3: CON-04, CON-02, CON-01  |  citados: nenhum  |  válida: sim
- Resposta: não encontrei

### P11 (David): fato sem número: conferir lendo
- Mensagem: digitei um numero errado na chave e mandei um pix pra pessoa errada, vcs conseguem devolver?
- Top-3: PRZ-02, PRZ-01, CON-10  |  citados: PRZ-02  |  válida: sim
- Resposta: Sinto muito pelo ocorrido. Quando um Pix é enviado por engano, não há devolução por fraude. A Vereda envia o pedido de devolução à instituição de quem recebeu em até 2 dias úteis, e a devolução depende da autorização de quem recebeu.

### P12 (David): ok na conferência automática
- Mensagem: quero fechar minha conta aqui, demora qts dias e precisa de alguma coisa?
- Top-3: PRZ-09, PRZ-05, CAR-04  |  citados: PRZ-09  |  válida: sim
- Resposta: Para encerrar sua conta, é necessário que ela esteja com saldo zero e sem faturas em aberto. Após o pedido, o encerramento ocorre em até 2 dias úteis.

### P13 (David): ok na conferência automática
- Mensagem: meu cartao rachou pq eu sentei em cima, paga qnt pra pedir outro?
- Top-3: TAR-06, TAR-08, CAR-02  |  citados: TAR-06, CAR-02  |  válida: sim
- Resposta: Sinto muito pelo ocorrido com seu cartão. Como o dano foi causado pelo uso, a emissão da segunda via tem um custo de R$ 15,00. O novo cartão físico será entregue em até 7 dias úteis, mas você já pode utilizar o cartão virtual no app assim que fizer o pedido.

### P14 (David): ok na conferência automática
- Mensagem: consigo pedir um cartao extra pro meu filho de 15 anos?
- Top-3: CAR-09, TAR-06, CAR-02  |  citados: CAR-09  |  válida: sim
- Resposta: Olá! Infelizmente, no momento, só é possível solicitar cartões adicionais para pessoas a partir de 16 anos. O titular pode pedir até 2 cartões adicionais sem anuidade.

### P15 (David): ok na conferência automática
- Mensagem: qual o limite de valor q eu posso mandar de pix depois das 20h?
- Top-3: TAR-04, PRZ-02, PRZ-01  |  citados: nenhum  |  válida: sim
- Resposta: não encontrei

### P16 (David): ok na conferência automática
- Mensagem: gastando no cartao de credito eu ganho cashback ou pontos?
- Top-3: TAR-07, TAR-09, CAR-06  |  citados: nenhum  |  válida: sim
- Resposta: não encontrei

### P17 (David): ok na conferência automática
- Mensagem: vou viajar pra fora e usar o cartao de credito, qual dolar vcs usam e tem alguma taxa em cima?
- Top-3: TAR-09, TAR-03, CON-04  |  citados: TAR-09  |  válida: sim
- Resposta: Para suas compras internacionais no crédito, utilizamos o câmbio do dia da compra, acrescido de um spread de 4% e o IOF da operação. A taxa aplicada será exibida na sua fatura ao lado de cada transação.

### P18 (David): fato sem número: conferir lendo
- Mensagem: clonaram meu cartao e passaram uma compra no debito, vcs devolvem o dinheiro na conta enquanto analisam?
- Top-3: CON-05, CON-03, PRZ-01  |  citados: CON-05  |  válida: sim
- Resposta: Sinto muito pelo ocorrido. Informo que, na contestação de compra no débito, não há crédito provisório: o valor só retorna à sua conta caso a contestação seja aceita após a nossa análise.

### P19 (David): ok na conferência automática
- Mensagem: vcs negaram meu pedido pra cancelar uma compra q eu nao fiz, ainda da pra pedir pra analisarem dnv? ate qnd?
- Top-3: CON-07, CON-04, CON-02  |  citados: CON-07  |  válida: sim
- Resposta: Sinto muito que sua contestação tenha sido recusada. Você pode recorrer da decisão uma única vez, dentro do prazo de até 10 dias corridos após o aviso da recusa.

### P20 (David): fato sem número: conferir lendo
- Mensagem: qnd q libera o papel do imposto de renda no app?
- Top-3: PRZ-10, TAR-10, CAR-01  |  citados: PRZ-10  |  válida: sim
- Resposta: Olá! O informe de rendimentos do ano anterior fica disponível no nosso app até o último dia útil de fevereiro.

### P21 (David): ok na conferência automática
- Mensagem: ja abri reclamacao no sac e nao resolveram nada, pra falar com a ouvidoria precisa de alguma coisa e qts dias eles levam pra responder?
- Top-3: PRZ-06, PRZ-05, CON-06  |  citados: PRZ-06  |  válida: sim
- Resposta: Para falar com a Ouvidoria, é necessário ter um protocolo de atendimento do SAC. O prazo para a Ouvidoria responder é de até 10 dias úteis.

### P22 (David): ok na conferência automática
- Mensagem: queria mudar o dia q vence minha fatura pro dia 12, pode? e qts dias antes ela fecha?
- Top-3: CAR-04, CAR-05, CAR-07  |  citados: CAR-04, CAR-05  |  válida: sim
- Resposta: Infelizmente, não é possível alterar o vencimento para o dia 12, pois as datas disponíveis são 5, 10, 15, 20 e 25. Você pode trocar a data uma vez a cada 6 meses. Sobre o fechamento, a fatura ocorre 7 dias corridos antes da data de vencimento.

### P23 (David): ok na conferência automática
- Mensagem: preciso sacar 3 mil reais num caixa eletronico hoje, tem algum limite de valor por saque?
- Top-3: TAR-02, TAR-03, CAR-10  |  citados: nenhum  |  válida: sim
- Resposta: não encontrei

### P24 (David): ok na conferência automática
- Mensagem: vcs oferecem emprestimo pessoal ou financiamento de carro?
- Top-3: CON-10, TAR-04, TAR-01  |  citados: nenhum  |  válida: sim
- Resposta: não encontrei

### P25 (Claude): ok na conferência automática
- Mensagem: comprei no credito numa loja aqui de BH faz uns 50 dias e quero contestar, ainda da tempo?
- Top-3: CON-02, CON-04, CON-03  |  citados: CON-02  |  válida: sim
- Resposta: Olá! Sim, ainda é possível contestar sua compra. O prazo para contestar compras nacionais no cartão de crédito é de até 90 dias corridos, contados da data da compra.

### P26 (Claude): ok na conferência automática
- Mensagem: fiz uma compra num site gringo em dolar no debito faz 45 dias e veio errado, ainda consigo contestar?
- Top-3: CON-04, CON-03, CON-02  |  citados: CON-04  |  válida: sim
- Resposta: Olá! Sim, você ainda consegue contestar. Compras feitas no exterior ou em moeda estrangeira, no crédito ou no débito, podem ser contestadas em até 60 dias corridos, contados da data da compra.

### P27 (Claude): ok na conferência automática
- Mensagem: ja saquei uma vez esse mes, se eu sacar num caixa em buenos aires sai de graca?
- Top-3: TAR-03, TAR-02, TAR-10  |  citados: TAR-03  |  válida: sim
- Resposta: Olá! Informo que saques em caixas eletrônicos fora do Brasil possuem o custo de R$ 24,00, acrescido do IOF da operação. Vale ressaltar que saques no exterior não fazem parte da franquia de saques gratuitos.

### P28 (Claude): ok na conferência automática
- Mensagem: cai num golpe de falso vendedor e fiz um pix faz uns 2 meses, ainda da pra pedir o dinheiro de volta?
- Top-3: PRZ-01, PRZ-02, CON-10  |  citados: PRZ-01  |  válida: sim
- Resposta: Sinto muito pelo ocorrido. Como você foi vítima de um golpe, é possível solicitar a devolução do Pix pelo nosso aplicativo, desde que o pedido seja aberto em até 80 dias corridos após a data da transação. Vale lembrar que a devolução depende da existência de saldo na conta de quem recebeu o valor.

### P29 (Claude): ok na conferência automática
- Mensagem: perdi meu cartao, em quantos dias chega o novo?
- Top-3: CAR-02, CAR-01, TAR-06  |  citados: CAR-02  |  válida: sim
- Resposta: Sinto muito pela perda do seu cartão. A segunda via do cartão físico será entregue em até 7 dias úteis após o seu pedido. Enquanto isso, um novo cartão virtual já está disponível no app para você utilizar.

### P30 (Claude): ok na conferência automática
- Mensagem: a loja mesmo cancelou minha compra no credito, em quanto tempo o valor volta?
- Top-3: PRZ-07, CON-05, CON-02  |  citados: PRZ-07  |  válida: sim
- Resposta: Olá! Quando o lojista cancela a compra, o estorno aparece na sua fatura ou conta em até 10 dias úteis após a Vereda receber o aviso da bandeira do cartão.

