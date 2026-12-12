# v1 — Comparação entre o prompt v1 e o prompt v2

**Resultado:** o prompt v2 venceu. No gabarito de 100 tickets, a urgência subiu de 83 para 91 acertos e o sentimento de 85 para 92; o tema foi de 98 para 99.

## O que mudou do v1 para o v2

O v2 é o v1 com duas linhas a mais, criadas a partir dos erros do v1. Nada mais no texto mudou.

| Regra nova | Erro do v1 que ela ataca |
|---|---|
| Sentimento: "Julgue o tom de quem escreve, não a gravidade do problema. Relatar um problema ou perguntar sobre ele, sem irritação, desespero ou ironia, é neutro." | 15 tickets neutros classificados como negativos, nenhum erro no sentido contrário: o modelo confundia a gravidade do problema com o tom do cliente. |
| Urgência: "Avalie a urgência pelos fatos (dinheiro saindo agora, golpe em andamento, necessidade para hoje), não pelo tom alarmado da mensagem." | Urgência exagerada 13 vezes e subestimada 4. |

## Resultado (acertos em 100 tickets)

| Campo | Prompt v1 | Prompt v2 |
|---|---|---|
| Tema | 98 | 99 |
| Urgência | 83 | 91 |
| Sentimento | 85 | 92 |

| Fonte | v1 (tema · urgência · sentimento) | v2 (tema · urgência · sentimento) |
|---|---|---|
| Escritos pelo David (20) | 19 · 18 · 15 | 19 · 19 · 17 |
| Públicos, BANKING77 (40) | 39 · 30 · 33 | 40 · 36 · 39 |
| Sintéticos (40) | 40 · 35 · 37 | 40 · 36 · 36 |

As duas regras corrigiram 21 erros e criaram 5. Saídas completas: `resultados/v1/previsoes_prompt_v1.csv`, `resultados/v1/previsoes_prompt_v2.csv` e os arquivos `erros_prompt_*.csv`.

## Por que o v2 venceu e o que ele piorou

- **Venceu porque corrigiu os dois vieses do v1.** Os erros de sentimento caíram de 15 para 8 e os de urgência, de 17 para 9.
- **Efeito colateral:** os 5 erros novos são todos de sentimento no sentido contrário (negativo → neutro), em casos de fronteira: "pix nao funciona", "O caixa eletrônico engoliu meu cartão.", uma contestação sem resposta há 15 dias. A regra corrigiu demais nesses casos.
- **O gabarito também oscila nessa fronteira:** textos de tom parecido foram rotulados ora neutro, ora negativo (ex.: "pix nao funciona" negativo e "limite do cartao sumiu" neutro). O gabarito não foi alterado depois de ver as respostas do modelo, para não inflar o resultado.

## Limitações desta comparação

- **Uma rodada de cada prompt.** O modelo varia um pouco entre rodadas mesmo com temperatura 0: o ticket T026 mudou de tema sem nenhuma regra de tema ter mudado. A variação entre rodadas não foi medida; parte da diferença pode ser essa variação.
- **O v2 foi ajustado olhando os erros do próprio gabarito**, e não exemplos separados. As regras são gerais e não citam tickets, mas o resultado do v2 tende a sair otimista.
- **Um único rotulador**, com fronteira neutro/negativo inconsistente em alguns casos.
