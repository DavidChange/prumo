# v5 — Conferência da API no ar: docker

Gerado por `src/v5/conferir_api.py`.

| Conferência | Resultado | Detalhe |
|---|---|---|
| No ar, sem chave | certo | 0.0 s |
| /sugerir recusa sem chave, com chave errada e com a do outro perfil | certo | [401, 401, 403] |
| /classificar recusa sem chave, com chave errada e com a do outro perfil | certo | [401, 401, 403] |
| /perguntar recusa sem chave, com chave errada e com a do outro perfil | certo | [401, 401, 403] |
| /sugerir cita a TAR-06 e mascara o CPF | certo | 1.9 s |
| /classificar responde tema cartao | certo | 0.7 s |
| /perguntar responde 53 | certo | 1.3 s |
