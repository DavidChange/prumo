# Devlog — Prumo

## 05/12/2026

### O que foi feito
- Criação do repositório Git local (`prumo`).
- Inclusão do `AGENTS.md` com as regras do projeto.
- Criação do `.gitignore` bloqueando `.env`, `.DS_Store`, `.venv/` e `__pycache__/`.
- Criação do `README.md` inicial e deste `docs/devlog.md`.

### Decisões tomadas
- Usar a branch `main` como branch principal.
- Publicar o repositório como público no GitHub.
- Fintech fictícia: **Vereda** (perfil: conta digital, Pix e cartão de crédito).
- **Prumo**: copiloto interno de atendimento da Vereda.

### Pendências
- Iniciar a v0: configurar o ambiente Python.

## 06/12/2026

### O que foi feito
- Adicionadas regras de execução ao `AGENTS.md` (`FIM DO PEDIDO`, confirmação antes de ações difíceis de desfazer, `git add` sempre pelo nome e mostrar `git status` e `git diff --stat` antes de cada commit).
- Criação do `docs/v0/problema_e_escopo.md` com a dor principal da Vereda (prazo/SLA e reincidência, vinda de experiência real em atendimento bancário), as 6 perguntas de negócio da v0, SLAs fictícios (24h, 48h e 72h corridas), data de corte fixa e limitações da v0.
- Criação do ambiente Python (.venv) com Python 3.14.10 e instalação do pandas 3.1.2, registrado no requirements.txt.

### Decisões tomadas
- Adotar mediana (via `pandas`) para tempo de resolução, excluindo tickets abertos.
- Definir SLAs fictícios em horas corridas (alta: 24h, média: 48h, baixa: 72h) e usar data de corte fixa para tornar os resultados reproduzíveis.
- Medir reincidência em janela de 30 dias a partir da data de abertura do ticket anterior no mesmo tema.

### Pendências
- Criar o CSV fictício de tickets seguindo os requisitos da seção 3 do `docs/v0/problema_e_escopo.md`.
- Entender o que é o .venv e como ativá-lo e desativá-lo no terminal.
