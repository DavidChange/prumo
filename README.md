# Prumo

Prumo é o copiloto interno de atendimento da **Vereda**, uma fintech fictícia de conta digital, Pix e cartão de crédito. O projeto é construído em versões (v0 a v5), tratando a Vereda como um cliente real: cada versão entrega código, documento do problema, estimativa de valor, plano de implantação e material de treinamento.

> Todos os dados são fictícios ou públicos. Nenhum número deste repositório descreve um banco ou cliente real.

| Versão | O que entrega | Situação |
|---|---|---|
| v0 | Base de dados e 6 indicadores de atendimento (Python, pandas, SQLite) | Concluída ([detalhes](docs/v0/README.md)) |
| **v1** | **Classificação de chamados com LLM, medida contra um gabarito de 100 rotulados à mão** | **Atual** |
| v2 | Agente em LangGraph que responde perguntas da supervisão a partir do banco | Próxima |
| v3 | Sugestão de resposta citando as políticas da Vereda (RAG) | |
| v4 | Observabilidade (LangFuse) e defesa contra prompt injection | |
| v5 | API em produção (FastAPI, Docker, Postgres com pgvector, deploy, servidor MCP) | |

## Problema (v1)

Quando um chamado chega, o atendente lê a mensagem e decide à mão o tema, a urgência e o tom. É trabalho repetitivo, feito sob pressão de fila. Quando a triagem erra, o chamado vai para a fila errada ou com a prioridade errada, a resolução atrasa e os indicadores da v0 (SLA e reincidência por tema) ficam distorcidos.

Detalhes: [`docs/v1/problema_e_escopo.md`](docs/v1/problema_e_escopo.md).

## Solução (v1)

Um script manda o texto de cada chamado ao **Gemini 3.1 Flash-Lite** e recebe de volta um JSON com três campos:

| Campo | Valores |
|---|---|
| `tema` | `pix`, `cartao`, `conta`, `contestacao_fraude`, `outro` |
| `urgencia` | `alta`, `media`, `baixa` |
| `sentimento` | `negativo`, `neutro`, `positivo` |

- **Saída estruturada:** o pedido ao modelo inclui um esquema com os valores permitidos.
- **Validação própria:** `validar_resposta` confere se veio um JSON com os 3 campos e só valores permitidos; resposta fora do formato conta como erro, nunca é descartada.
- **Provedor isolado:** só a função `chamar_gemini` sabe que o provedor é o Google; trocar de provedor muda uma função.
- **Avaliação honesta:** o acerto é medido contra um gabarito de 100 chamados rotulados à mão, às cegas, e reportado por fonte.
- **Testes:** pytest cobre o caminho feliz e cada tipo de resposta inválida.

## Diagrama

```mermaid
flowchart LR
    subgraph Dados
        A[40 públicos<br/>BANKING77 traduzidos] --> D[data/v1/gabarito.csv<br/>100 rotulados à mão]
        B[40 sintéticos] --> D
        C[20 escritos à mão,<br/>bagunçados] --> D
    end
    D --> E[src/v1/classificar.py<br/>prompt v1 ou v2]
    E -->|texto + esquema| F[Gemini 3.1 Flash-Lite]
    F -->|JSON| G[validar_resposta]
    G --> H[resultados/v1/<br/>previsoes_prompt_*.csv]
    H --> I[src/v1/avaliar.py]
    D --> I
    I --> J[acerto por campo, fonte e tema<br/>tabelas de confusão<br/>lista de erros]
```

## Demonstração

![Prumo v1 no terminal: os 9 testes do pytest passando e o acerto do prompt v2 por campo e por fonte](docs/v1/prumo_v1.gif)

## Como rodar (Mac)

```bash
git clone https://github.com/DavidChange/prumo.git
cd prumo
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt

# Chave de API do Gemini (crie em aistudio.google.com); o .env já é ignorado pelo Git
echo "GEMINI_API_KEY=sua_chave_aqui" > .env

# Classificar os 100 chamados (cerca de 9 minutos por causa do limite gratuito)
caffeinate -i python src/v1/classificar.py --prompt v2

# Medir o acerto (não chama a API)
python src/v1/avaliar.py --prompt v2

# Testes
pytest
```

As previsões das duas rodadas já estão em `resultados/v1/`, então o `avaliar.py` roda sem chave de API.

## Resultados medidos (100 chamados do gabarito)

| Campo | Prompt v1 | Prompt v2 |
|---|---|---|
| Tema | 98 | **99** |
| Urgência | 83 | **91** |
| Sentimento | 85 | **92** |

Nenhuma resposta fora do formato nas 200 chamadas.

**Por fonte (prompt v2, tema · urgência · sentimento):** escritos à mão 19 · 19 · 17 de 20; públicos 40 · 36 · 39 de 40; sintéticos 40 · 36 · 36 de 40.

**Por que o v2 venceu:** a tabela de confusão do v1 mostrou dois vieses. Todos os 15 erros de sentimento eram `neutro` → `negativo`: o modelo confundia a gravidade do problema com o tom do cliente. Na urgência, ele exagerou 13 vezes e subestimou 4. O v2 é o v1 com duas regras a mais (sentimento pelo tom, urgência pelos fatos), que corrigiram 21 erros e criaram 5. Detalhes: [`docs/v1/comparacao_prompts.md`](docs/v1/comparacao_prompts.md).

**Valor estimado:** só compensa a partir de cerca de 100 chamados por semana; com 1.000 por semana, R$ 18.667 a R$ 45.000 por ano em tempo de triagem liberado, com premissas de tempo que são hipóteses. A API custa cerca de US$ 0,24 por 1.000 chamados. Ver [`docs/v1/estimativa_de_valor.md`](docs/v1/estimativa_de_valor.md).

## Limitações

- **Gabarito pequeno e de um só rotulador.** Com 100 chamados, cada erro move a taxa em 1 ponto; num tema com 20 chamados, 5 pontos. A fronteira entre `neutro` e `negativo` ficou inconsistente em alguns rótulos.
- **Sintéticos são fáceis.** O tema dado pelo rotulador bateu 40 de 40 com a intenção de quem gerou os sintéticos. Por isso o acerto é reportado por fonte.
- **O prompt v2 foi ajustado olhando os erros do próprio gabarito**, e não exemplos separados. As regras são gerais, mas o resultado do v2 tende a sair otimista.
- **Uma rodada de cada prompt.** O modelo varia um pouco entre rodadas mesmo com temperatura 0 (um chamado mudou de tema sem mudança nas regras de tema); essa variação não foi medida.
- **Efeito colateral do v2:** 5 chamados `negativo` viraram `neutro` em casos de fronteira.
- **Só 3 chamados `positivo`:** o acerto nessa classe não diz nada.
- **Adaptação ao Brasil:** os públicos vêm de um banco britânico; transferências domésticas viraram "Pix" na tradução.
- **Nível gratuito da API:** o Google usa os dados enviados para melhorar os produtos dele. Aceitável só porque os dados são fictícios; com dados reais, só o nível pago.
- **Sem defesa contra prompt injection** (v4) e **sem integração com o sistema de chamados** (v5): a v1 roda em lote sobre um CSV.

## Dados e crédito

- **Públicos:** 40 frases do [BANKING77](https://github.com/PolyAI-LDN/task-specific-datasets) (Casanueva et al., 2020, PolyAI), licença [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/), traduzidas e adaptadas para o português. Origem, amostragem e adaptações em [`data/v1/FONTES.md`](data/v1/FONTES.md).
- **Sintéticos:** 40 escritos por um modelo Claude (Anthropic); o classificador é de outra família (Gemini).
- **Escritos à mão:** 20 mensagens com erros de digitação, dois assuntos, ironia e mensagens muito curtas.

## Documentos da v1

- [Problema e escopo fechado](docs/v1/problema_e_escopo.md)
- [Critérios de rotulagem](docs/v1/criterios_de_rotulagem.md)
- [Comparação entre prompts](docs/v1/comparacao_prompts.md)
- [Estimativa de valor](docs/v1/estimativa_de_valor.md)
- [Plano de implantação](docs/v1/plano_de_implantacao.md)
- [Material de treinamento](docs/v1/material_de_treinamento.md)
- [Devlog](docs/devlog.md)

## Próximos passos

- **Medir a variação entre rodadas** (rodar cada prompt mais de uma vez) antes de qualquer novo ajuste de prompt.
- **Testar com chamados reais**, rotulados por mais de uma pessoa, e ajustar o prompt com exemplos fora do gabarito.
- **v2:** um agente em LangGraph para a supervisão perguntar em português ("quantos chamados de cartão nesta semana?") e receber a resposta a partir do banco da v0.
