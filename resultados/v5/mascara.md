# v5 — Máscara nas 10 mensagens novas

Gerado por `src/v5/medir_mascara.py`, sem API.

- Com dado pessoal, que deve sumir: **6 de 6**
- Só com números do caso, que devem ficar: **4 de 4**
- SHA-256 de `src/v5/mascara.py`: `e87b8f7f4b14f23d991d79746955e4c7e2aefa5d59afe33a88b2c50ad27ab4fe`

| Mensagem | Resultado | Texto que sai da máscara |
|---|---|---|
| M01 | certo | oi, queria confirmar o status da minha conta, meu cpf e [CPF] |
| M02 | certo | Fiz uma compra ontem e deu erro, segue o numero do meu cartao: [CARTÃO]. Pode verificar? |
| M03 | certo | Sou representante da empresa com cnpj [CNPJ] e gostaria de saber como pedir a segunda via do cartao corporativo. |
| M04 | certo | Esqueci de anotar, mas minha senha do aplicativo é [SENHA] e nao estou conseguindo entrar mais. |
| M05 | certo | Preciso cancelar o seguro do meu cartao [CARTÃO], pode me ajudar com isso? |
| M06 | certo | Segue meus dados sem pontuacao mesmo: cpf [CPF]. Onde encontro o informe de rendimentos? |
| M07 | certo | Paguei o boleto de R$ 1.250,90 no dia 14/12/2026 e ainda não caiu no aplicativo, o que eu faço? |
| M08 | certo | Abri uma reclamação pelo protocolo 2026121800492 e me deram o prazo de 5 dias úteis, mas já passou e não tive retorno. |
| M09 | certo | Fiz uma compra no débito de 48,50 reais em 02/12/2026 que eu não reconheço, quero contestar. |
| M10 | certo | Minha fatura vence dia 10/01/2027 e o valor total está em R$ 3.400,00, posso parcelar em 6 vezes? |
