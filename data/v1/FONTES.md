# Fontes dos tickets da v1

## Conjunto público: BANKING77 (PolyAI)

- **Arquivo:** `publicos_banking77.csv` (40 tickets, `PUB-01` a `PUB-40`).
- **Origem:** BANKING77, de Casanueva et al. (2020), "Efficient Intent Detection with Dual Sentence Encoders". Dados em github.com/PolyAI-LDN/task-specific-datasets.
- **Licença:** Creative Commons Attribution 4.0 International (CC BY 4.0). Este arquivo é uma **adaptação**: as frases foram traduzidas para o português e adaptadas à Vereda.
- **Como a amostra foi feita:** 40 frases sorteadas (semente 42) do conjunto de teste do BANKING77, a partir de uma lista de intenções escolhidas para cobrir os temas da Vereda: transferências, cartão, conta, transações não reconhecidas e câmbio (este último deve cair em `outro`, porque câmbio não faz parte dos temas da Vereda).
- **Adaptações feitas na tradução:**
  - transferências domésticas viraram "Pix" (o BANKING77 vem de um banco britânico, onde o Pix não existe);
  - transferências internacionais e moedas estrangeiras foram mantidas como estão;
  - erros de digitação, falta de acento e pontuação estranha do original foram reproduzidos em português (ex.: "Tentie", "nao entendo pq").
- **Colunas:** `ticket_id`, `texto` (o que o classificador recebe), `texto_original` e `intencao_banking77` (só para rastreabilidade; não entram na rotulagem nem no prompt).

## Sintéticos (a fazer)

## Escritos pelo David (a fazer)
