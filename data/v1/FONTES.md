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

## Sintéticos

- **Arquivo:** `sinteticos.csv` (40 tickets, `SIN-01` a `SIN-40`).
- **Origem:** escritos por um modelo Claude (Anthropic) em 10/12/2026. O classificador da v1 é o Gemini, de outra família, para o gerador e o classificador não serem o mesmo modelo.
- **Distribuição pretendida:** pix 9, cartao 9, contestacao_fraude 9, conta 8, outro 5, com urgência e sentimento variados.
- **`sinteticos_intencao.csv`:** o rótulo que o gerador tinha em mente ao escrever cada ticket. **Não é gabarito** e não deve ser consultado na rotulagem; serve só para comparar depois com o rótulo do David.

## Escritos pelo David

- **Arquivo:** `escritos_david.csv` (20 tickets, `DAV-01` a `DAV-20`), escritos em 12/12/2026 como cliente real escreve: abreviações, erros de digitação, dois assuntos, ironia, mensagens muito curtas e fora do escopo.

## Planilha de rotulagem

- **`rotulagem.csv`:** os 100 tickets embaralhados (semente 2026), com id neutro (`T001` a `T100`) e só o texto, para a rotulagem não ser influenciada pela fonte.
- **`mapa_ids.csv`:** liga cada `T001`… ao id original (`PUB-`, `SIN-`, `DAV-`), para calcular o acerto por fonte depois.
