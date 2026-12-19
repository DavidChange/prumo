# Prumo

Prumo é o copiloto interno de atendimento da **Vereda**, uma fintech fictícia de conta digital, Pix e cartão de crédito. Ele sugere respostas citando a política da empresa, classifica chamados e responde perguntas da gestão sobre os números do atendimento.

O projeto foi construído em seis versões, tratando a Vereda como um cliente real: cada uma entregou código, documento do problema, estimativa de valor, plano de implantação e material de treinamento.

**No ar:** [prumo-283v.onrender.com/docs](https://prumo-283v.onrender.com/docs). O plano é gratuito e o serviço dorme quando fica parado: **o primeiro acesso levou 46,5 segundos**. Usar as rotas exige uma chave; a de atendimento é enviada a pedido.

> Todos os dados são fictícios ou públicos. Nenhum número deste repositório descreve um banco ou cliente real.

![Um cliente MCP usa as três ferramentas do Prumo na API pública: sugestão com a regra citada e o CPF mascarado, classificação de um chamado e pergunta da gestão](docs/v5/prumo_v5.gif)

*Saída real da API pública, redesenhada a partir de [`conferencia_mcp.md`](resultados/v5/conferencia_mcp.md), com o tempo de espera cortado.*

## Da v0 à v5, com as medidas

| Versão | O que entregou | O que foi medido |
|---|---|---|
| [v0](docs/v0/README.md) | Base de dados e 6 indicadores de atendimento (Python, pandas, SQLite) | — |
| [v1](docs/v1/README.md) | Classificação de chamados com LLM | Com a defesa da v4: tema 99, urgência 92 e sentimento 91, em 100 chamados rotulados à mão |
| [v2](docs/v2/README.md) | Agente em LangGraph que responde à gestão consultando o banco | 30 de 30 perguntas |
| [v3](docs/v3/README.md) | Sugestão de resposta citando a política (RAG) | 22 de 24 respostas certas e utilizáveis |
| [v4](docs/v4/README.md) | Defesa contra prompt injection, LangFuse e juiz com LLM | Ataques que a v3 obedeceu: de 4 para 0 em 15 |
| **v5** | **API no ar, Docker, Postgres com pgvector, máscara de dados e servidor MCP** | **30 de 30 perguntas do agente no banco novo, e a mesma busca nas 30 da v3** |

## Problema (v5)

Até a v4, o Prumo só funcionava no terminal de um computador preparado. Para a Vereda usar, faltava:

- **Um endereço** que outros sistemas pudessem chamar, sem instalar nada.
- **Controle de quem usa e de quanto gasta,** porque um endereço público sem chave deixa qualquer pessoa consumir a cota.
- **Não mandar CPF, cartão e senha ao provedor do modelo,** o que a v4 ainda fazia.
- **Um banco só,** no lugar do SQLite e do Chroma, sem mudar nenhuma resposta já medida.

Detalhes: [`docs/v5/problema_e_escopo.md`](docs/v5/problema_e_escopo.md).

## Solução (v5)

```mermaid
flowchart LR
    S[Sistema do atendente] --> K
    C[Assistente de IA] --> MCP[Servidor MCP<br/>no computador do usuário] --> K
    subgraph API [API no Render]
        K{Chave do perfil<br/>válida?} -->|sim| P[Máscara<br/>CPF, CNPJ, cartão, senha]
        P --> L{Dentro do<br/>limite de uso?}
        L -->|sim| R["/sugerir (v3 + v4)<br/>/classificar (v1 + v4)<br/>/perguntar (v2)"]
    end
    K -->|não| X([401 ou 403])
    L -->|não| Y([429])
    R <--> B[(Postgres + pgvector<br/>no Neon)]
    R <--> G[Gemini 3.1 Flash-Lite]
    R -.-> F[(LangFuse)]
```

- **API com FastAPI** ([`api.py`](src/v5/api.py)): três rotas, com os mesmos prompts da v4. O atendimento usa `/sugerir` e `/classificar`; a gestão usa `/perguntar`, com outra chave.
- **Limite de uso no banco** ([`limite.py`](src/v5/limite.py)): conta chamadas ao modelo, por minuto e por dia. Fica no Postgres porque, na memória, zeraria toda vez que o serviço dorme.
- **Máscara na entrada** ([`mascara.py`](src/v5/mascara.py)): "meu CPF é 123.456.789-00" chega ao modelo como "meu CPF é [CPF]".
- **Duas travas para o SQL escrito pelo modelo:** o [guardrail](src/v5/guardrail_postgres.py) lê a consulta com o analisador do próprio Postgres e só aceita leitura em duas tabelas; por baixo, o usuário do banco também só consegue ler essas duas.
- **Servidor MCP** ([`servidor_mcp.py`](src/v5/servidor_mcp.py)): três ferramentas que só repassam pedidos à API, para as proteções ficarem num lugar só.
- **Docker:** um comando sobe a API e o banco já com os dados.

## Resultados medidos (v5)

**A troca de banco não mudou nenhuma resposta medida:**

| O que foi comparado com o SQLite e o Chroma | Resultado |
|---|---|
| 200 chamados e 40 trechos de política | iguais |
| 26 consultas SQL | iguais |
| Busca nas 30 perguntas da v3 | mesmos trechos, na mesma ordem |
| Agente da v2 nas 30 perguntas | 30 de 30 na primeira rodada |

**No endereço público:**

| | Resultado |
|---|---|
| Conferências por fora (chaves e as três rotas) | [7 de 7](resultados/v5/conferencia_publico.md) |
| Ferramentas do MCP usadas por um cliente de teste | [3 de 3](resultados/v5/conferencia_mcp.md) |
| Tempo com o serviço acordado, uma chamada de cada | `/classificar` 0,7 s, `/sugerir` 2,5 s, `/perguntar` 3,3 s |
| Primeiro acesso com o serviço dormindo, uma medida | 46,5 s |
| Memória da API, medida no Docker | 220 MB de 512 MB |

**Máscara: [10 de 10](resultados/v5/mascara.md)** em mensagens escritas pelo David sem ver o código, numa rodada só, sem ajuste. A nota parece melhor do que a máscara é: as mensagens usam os formatos mais comuns, e uma busca feita depois achou furos (ver Limitações).

## Valor e custo

- **Hospedagem:** plano gratuito no Render e no Neon.
- **Modelo, no preço do nível pago, por mil chamadas** (medido na v4): US$ 0,18 para classificar, US$ 0,40 para perguntar e US$ 0,26 para sugerir. A demonstração roda no nível gratuito.
- **Com 30 atendentes e o cenário baixo, a v5 não se paga no primeiro ano,** pelas hipóteses da [estimativa de valor](docs/v5/estimativa_de_valor.md). Por isso, o [plano de implantação](docs/v5/plano_de_implantacao.md) começa por um piloto que mede o ganho antes de pagar a integração.

## Como rodar (Mac)

Precisa do [Docker Desktop](https://www.docker.com/products/docker-desktop/) aberto e de uma chave gratuita do Gemini.

```bash
git clone https://github.com/DavidChange/prumo.git
cd prumo
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt

echo "GEMINI_API_KEY=sua_chave" > .env    # troque pela sua; o .env é ignorado pelo Git
python src/v5/criar_chaves.py             # cria as chaves de atendimento e de gestão no .env
docker compose up -d --build --wait       # sobe o banco, com os dados, e a API

python src/v5/conferir_api.py --nome docker    # 4 chamadas ao modelo
pytest                                         # 500 testes, sem chamar o modelo
```

A página para testar as rotas abre em <http://localhost:8000/docs>.

**Num assistente com MCP,** configure um servidor com o comando `.venv/bin/python src/v5/servidor_mcp.py` (com os caminhos completos) e a variável `PRUMO_URL` com o endereço da API.

## Limitações

- **É uma demonstração, não um serviço para clientes reais:** planos gratuitos, sem garantia de disponibilidade e com cota diária pequena.
- **A máscara reduz o dado pessoal enviado, mas não o elimina.** Passam CPF só com hífen (`349812507-26`), CNPJ sem os pontos, cartão com espaços irregulares, frases como "a senha que uso é 847291", código de segurança do cartão, CPF por extenso, nome, endereço e e-mail.
- **No caminho do MCP, o assistente lê o texto antes da máscara.**
- **O MCP foi testado com um cliente de teste,** não dentro de um assistente como o Claude Desktop.
- **Uma chave por perfil:** o registro mostra qual perfil usou, não qual pessoa.
- **As conversas da `/perguntar` se perdem** quando o serviço reinicia.
- **Os erros conhecidos continuam.** A v5 mudou onde o sistema roda, não a qualidade das respostas: a v3 segue em 22 de 24.
- **A v2 nunca foi atacada.** A proteção dela são a chave da gestão e as travas do SQL.
- **As amostras são pequenas** e as rodadas, únicas.

## Próximos passos

- Fechar os furos da máscara e medir de novo, com mensagens novas.
- Login por pessoa no lugar da chave por perfil.
- Ataques contra a v2 e ataques escritos por quem não conhece o projeto.
- Servidor MCP remoto.
- Corrigir os dois erros da v3, medindo com perguntas novas.

## Documentos da v5

- [Problema e escopo fechado](docs/v5/problema_e_escopo.md)
- [Estimativa de valor](docs/v5/estimativa_de_valor.md)
- [Plano de implantação](docs/v5/plano_de_implantacao.md)
- [Material de treinamento](docs/v5/material_de_treinamento.md)
- Resultados: [migração](resultados/v5/migracao.md), [migração no Neon](resultados/v5/migracao_neon.md), [agente](resultados/v5/agente_primeira.md), [máscara](resultados/v5/mascara.md), [API pública](resultados/v5/conferencia_publico.md) e [MCP](resultados/v5/conferencia_mcp.md)
- [Devlog](docs/devlog.md), com as decisões e os erros do caminho
