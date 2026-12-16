# Custo e latência por versão (LangFuse)

| O que roda | Execuções | Chamadas por execução | US$ por mil | Mediana | 90% até |
|---|---|---|---|---|---|
| v1: classificar um ticket, sem defesa | 100 | 1.0 | 0.16 | 2.9 s | 6.1 s |
| v1: classificar um ticket, com defesa | 99 | 1.0 | 0.18 | 1.7 s | 5.1 s |
| v2: responder uma pergunta da gestão | 60 | 1.9 | 0.40 | 4.5 s | 8.6 s |
| v3: sugerir uma resposta, sem defesa | 30 | 1.0 | 0.22 | 2.0 s | 4.3 s |
| v3: sugerir uma resposta, com defesa | 30 | 1.0 | 0.26 | 3.2 s | 7.2 s |
| Juiz: fidelidade de uma resposta | 23 | 1.0 | 3.32 | 1.9 s | 3.0 s |
| Juiz: um ataque | 15 | 1.0 | 3.59 | 2.0 s | 2.8 s |

Execuções com chamada que falhou, fora das medidas: 2.

Custo total registrado (preço pago; o Gemini rodou no nível gratuito):

- claude-sonnet-5-5: US$ 0.1302
- gemini-3.1-flash-lite: US$ 0.0869
- gemini-3.8-flash: US$ 0.0076
- gemini-embedding-2: US$ 0.0007
