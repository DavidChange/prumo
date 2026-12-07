# Casos plantados — Oráculo da v0 (Vereda)

Data de corte fixa: `2026-11-30 23:59:59`

Cada item abaixo é um caso criado de propósito em `data/tickets.csv` (clientes exclusivos `CLI-901` a `CLI-915`) e o resultado esperado para ele individualmente nas consultas da v0.

## Reincidência em até 30 dias
- **TKT-0017** (`CLI-901`, tema `pix`, prioridade `alta`, abertura `2026-09-10 10:00:00`, resolução `2026-09-10 18:00:00`): CLI-901: 1º ticket em pix (base da reincidência de 5 dias); resolvido em 8h (dentro do SLA).
- **TKT-0032** (`CLI-901`, tema `pix`, prioridade `alta`, abertura `2026-09-15 14:00:00`, resolução `2026-09-16 02:00:00`): CLI-901: reincidente em pix (5 dias após o anterior); resolvido em 12h (dentro do SLA).
- **TKT-0041** (`CLI-903`, tema `conta`, prioridade `baixa`, abertura `2026-09-20 08:00:00`, resolução `2026-09-21 08:00:00`): CLI-903: 1º ticket em conta (base da borda exata de 30 dias); resolvido em 24h (dentro do SLA).
- **TKT-0070** (`CLI-902`, tema `cartao`, prioridade `media`, abertura `2026-10-01 09:00:00`, resolução `2026-10-02 09:00:00`): CLI-902: 1º ticket em cartao (base da reincidência de 15 dias); resolvido em 24h (dentro do SLA).
- **TKT-0096** (`CLI-902`, tema `cartao`, prioridade `media`, abertura `2026-10-16 11:00:00`, resolução `2026-10-17 05:00:00`): CLI-902: reincidente em cartao (15 dias após o anterior); resolvido em 18h (dentro do SLA).
- **TKT-0108** (`CLI-903`, tema `conta`, prioridade `baixa`, abertura `2026-10-20 20:00:00`, resolução `2026-10-21 20:00:00`): CLI-903: reincidente em conta — borda de 30 dias por calendário (20/09 -> 20/10, ignorando a hora); resolvido em 24h (dentro do SLA).

## Repetição acima de 30 dias
- **TKT-0007** (`CLI-904`, tema `pix`, prioridade `alta`, abertura `2026-09-05 22:00:00`, resolução `2026-09-06 06:00:00`): CLI-904: 1º ticket em pix (base da borda de 31 dias); resolvido em 8h (dentro do SLA).
- **TKT-0013** (`CLI-905`, tema `contestacao_fraude`, prioridade `alta`, abertura `2026-09-08 11:00:00`, resolução `2026-09-08 21:00:00`): CLI-905: 1º ticket em contestacao_fraude (base da repetição de 45 dias); resolvido em 10h (dentro do SLA).
- **TKT-0079** (`CLI-904`, tema `pix`, prioridade `alta`, abertura `2026-10-06 06:00:00`, resolução `2026-10-06 14:00:00`): CLI-904: NÃO reincidente em pix — borda de 31 dias por calendário (05/09 -> 06/10, ignorando a hora); resolvido em 8h (dentro do SLA).
- **TKT-0112** (`CLI-905`, tema `contestacao_fraude`, prioridade `alta`, abertura `2026-10-23 15:00:00`, resolução `2026-10-24 03:00:00`): CLI-905: NÃO reincidente em contestacao_fraude (45 dias após o anterior); resolvido em 12h (dentro do SLA).

## Outliers de tempo de resolução
- **TKT-0024** (`CLI-906`, tema `contestacao_fraude`, prioridade `alta`, abertura `2026-09-12 10:00:00`, resolução `2026-09-27 10:00:00`): outlier resolvido em 360h (15 dias); entra na pergunta 4 puxando a média acima da mediana; fora do SLA (> 24h) na pergunta 5.
- **TKT-0075** (`CLI-907`, tema `cartao`, prioridade `media`, abertura `2026-10-03 14:00:00`, resolução `2026-10-23 14:00:00`): outlier resolvido em 480h (20 dias); entra na pergunta 4 puxando a média acima da mediana; fora do SLA (> 48h) na pergunta 5.
- **TKT-0086** (`CLI-908`, tema `pix`, prioridade `alta`, abertura `2026-10-10 09:00:00`, resolução `2026-10-20 09:00:00`): outlier resolvido em 240h (10 dias); entra na pergunta 4 puxando a média acima da mediana; fora do SLA (> 24h) na pergunta 5.

## Abertos dentro do SLA
- **TKT-0193** (`CLI-911`, tema `conta`, prioridade `baixa`, abertura `2026-11-28 18:00:00`, resolução `(aberto)`): aberto (baixa) na pergunta 3; fora da conta na pergunta 4; fora da conta na pergunta 5 (~54h até o corte, SLA 72h).
- **TKT-0196** (`CLI-910`, tema `cartao`, prioridade `media`, abertura `2026-11-29 12:00:00`, resolução `(aberto)`): aberto (media) na pergunta 3; fora da conta na pergunta 4; fora da conta na pergunta 5 (~36h até o corte, SLA 48h).
- **TKT-0199** (`CLI-909`, tema `pix`, prioridade `alta`, abertura `2026-11-30 14:00:00`, resolução `(aberto)`): aberto (alta) na pergunta 3; fora da conta na pergunta 4; fora da conta na pergunta 5 (apenas ~10h até o corte, SLA 24h).

## Abertos fora do SLA
- **TKT-0184** (`CLI-915`, tema `conta`, prioridade `baixa`, abertura `2026-11-25 09:00:00`, resolução `(aberto)`): aberto (baixa) na pergunta 3; fora da conta na pergunta 4; fora do SLA na pergunta 5 (~135h até o corte, SLA 72h).
- **TKT-0186** (`CLI-914`, tema `cartao`, prioridade `media`, abertura `2026-11-26 10:00:00`, resolução `(aberto)`): aberto (media) na pergunta 3; fora da conta na pergunta 4; fora do SLA na pergunta 5 (~110h até o corte, SLA 48h).
- **TKT-0188** (`CLI-913`, tema `pix`, prioridade `alta`, abertura `2026-11-27 15:00:00`, resolução `(aberto)`): aberto (alta) na pergunta 3; fora da conta na pergunta 4; fora do SLA na pergunta 5 (~81h até o corte, SLA 24h).
- **TKT-0190** (`CLI-912`, tema `contestacao_fraude`, prioridade `alta`, abertura `2026-11-28 10:00:00`, resolução `(aberto)`): aberto (alta) na pergunta 3; fora da conta na pergunta 4; fora do SLA na pergunta 5 (~62h até o corte, SLA 24h).
