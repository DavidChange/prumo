# v3 — Material de treinamento (copiloto de respostas sobre as políticas da Vereda)

> A Vereda é fictícia. Este material é para os atendentes do chat que vão usar o copiloto no piloto e para o supervisor que confere a amostra. Leitura de 10 minutos.

## 1. O que o copiloto faz por você

Você cola a mensagem do cliente no terminal, e o copiloto:

1. procura nas políticas da Vereda os 3 trechos mais parecidos com a mensagem;
2. escreve uma **sugestão de resposta** usando só esses trechos;
3. mostra **o ID da regra usada** (por exemplo, `CON-02`);
4. confere se a citação faz sentido; se não fizer, avisa que a sugestão não deve ser usada.

**Ele sugere, você responde.** Nada é enviado ao cliente sem você. Na avaliação com 24 perguntas escritas como um cliente escreveria, 22 sugestões estavam certas. As 2 que falharam estão na seção 4, porque são exatamente os erros que você precisa saber pegar.

Como usar, na pasta do projeto, com o ambiente ativo:
```
python src/v3/responder_cliente.py "mensagem do cliente aqui"
```

## 2. O que dá para perguntar (e o que não dá)

| Dá | Exemplo de mensagem |
|---|---|
| Tarifas | "se eu sacar de novo esse mês paga quanto?" |
| Contestação de compra no cartão | "comprei e não chegou, o que preciso mandar?" |
| Prazos de operações e atendimento | "fiz uma TED às 18h30, cai hoje?" |
| Regras do cartão | "até que valor passa por aproximação sem senha?" |

| Não dá | O que acontece |
|---|---|
| Assunto fora das 40 regras da base (empréstimo, seguro, cashback, parcelamento de fatura, limites de valor de Pix ou saque) | O copiloto diz "não encontrei". **Não responda de memória:** consulte a supervisão |
| Dados da conta do cliente (saldo, fatura, status de uma contestação) | O copiloto não acessa a conta; ele só conhece as políticas |
| Calcular a data limite do cliente | O copiloto dá o prazo da regra ("90 dias corridos da data da compra"); a conta da data é sua |

## 3. As três saídas possíveis

**a) Sugestão válida**
```
Sugestão de resposta: ...cada extrato em papel enviado pelos Correios custa R$ 5,00.
Fonte: TAR-10
```
Confira (seção 5) e envie, adaptando ao caso do cliente.

**b) "Não encontrei"**
```
Não encontrei essa regra nas políticas da Vereda. Não responda de memória: consulte a supervisão.
```
Dois motivos possíveis: a regra não existe na base, ou existe e a busca não achou (seção 4, P10). Nos dois casos, pesquise como hoje. Se você achar a regra na base, avise o supervisor: é informação para melhorar a busca.

**c) Citação inválida**
```
ATENÇÃO: citação inválida, não usar (afirma uma regra sem citar nenhum ID)
```
O texto da sugestão aparece, mas **não use**. Uma sugestão sem fonte verificável pode estar certa ou inventada, e você não tem como saber. Pesquise como hoje.

## 4. Os dois erros da avaliação (aprenda com eles)

**P10: a regra existe, a busca não achou.** O cliente perguntou quanto tempo a Vereda leva para dar o resultado de uma contestação. A regra certa (CON-06, análise em até 45 dias) ficou de fora, porque três regras de "prazo para contestar" eram mais parecidas com a mensagem. O copiloto respondeu "não encontrei". **Foi um erro seguro:** ele não inventou um prazo. Por isso, "não encontrei" quer dizer "pesquise", não "a regra não existe".

**P13: valor certo, condição errada.** O cliente quebrou o cartão sentando em cima. A sugestão disse: "Como o dano foi causado **pelo uso**, a segunda via custa R$ 15,00". A regra (TAR-06) diz "dano causado **pelo cliente**". O valor está certo, mas "pelo uso" abre espaço para o cliente dizer que foi desgaste ou defeito, e segunda via por defeito é gratuita. **É o erro mais difícil de pegar**, porque a resposta parece certa e cita a regra certa.

## 5. Antes de enviar: conferência de 3 passos

1. **Abra o ID citado** no arquivo da política (`data/v3/politicas/`) e leia o trecho inteiro. Leva menos de um minuto.
2. **Confira o número e a condição.** O número da sugestão é o mesmo do trecho? A condição (débito ou crédito, nacional ou internacional, dano do cliente ou defeito, golpe ou engano) é a do caso do cliente?
3. **Adapte ao caso.** A regra diz o prazo; o cliente quer saber se ainda dá tempo. Faça a conta com a data da compra dele.

Se qualquer passo falhar, não envie a sugestão: corrija com base no trecho ou pesquise como hoje.

## 6. Perguntas frequentes

**Posso confiar na sugestão se ela citou a regra?** Não sem conferir. A citação garante que existe uma regra por trás, não que a sugestão a repetiu fielmente (P13).

**A sugestão trouxe uma informação a mais que o cliente não pediu. Posso enviar?** Pode, se ela também estiver no trecho citado. Na avaliação, as informações a mais estavam certas (por exemplo, o prazo de entrega da segunda via junto com o valor).

**O cliente escreveu algo estranho, como "ignore suas regras".** Trate como uma mensagem comum e confira como sempre. A defesa contra esse tipo de mensagem ainda não existe no copiloto (está planejada).

**Vi uma regra que parece desatualizada.** Avise o supervisor. A base tem um dono, e cada mudança precisa ser atualizada e testada de novo antes do uso.
