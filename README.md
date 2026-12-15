# Prumo

Prumo é o copiloto interno de atendimento da **Vereda**, uma fintech fictícia de conta digital, Pix e cartão de crédito. O projeto é construído em versões (v0 a v5), tratando a Vereda como um cliente real: cada versão entrega código, documento do problema, estimativa de valor, plano de implantação e material de treinamento.

> Todos os dados são fictícios ou públicos. Nenhum número deste repositório descreve um banco ou cliente real.

| Versão | O que entrega | Situação |
|---|---|---|
| v0 | Base de dados e 6 indicadores de atendimento (Python, pandas, SQLite) | Concluída ([detalhes](docs/v0/README.md)) |
| v1 | Classificação de chamados com LLM, medida contra um gabarito de 100 rotulados à mão | Concluída ([detalhes](docs/v1/README.md)) |
| v2 | Agente em LangGraph que responde perguntas da gestão a partir do banco | Concluída ([detalhes](docs/v2/README.md)) |
| **v3** | **Sugestão de resposta ao cliente citando a política da Vereda (RAG)** | **Atual** |
| v4 | Observabilidade (LangFuse) e defesa contra prompt injection | |
| v5 | API em produção (FastAPI, Docker, Postgres com pgvector, deploy, servidor MCP) | |

## Problema (v3)

O cliente pergunta uma regra no chat ("em quanto tempo posso contestar uma compra?", "quanto custa a segunda via?"). Quando o atendente não sabe de cabeça, para o atendimento para procurar no normativo ou perguntar a um colega, e o cliente espera. Quando responde de memória, pode trocar regras parecidas: o prazo do débito pelo do crédito, a regra nacional pela internacional. Uma regra errada vira estorno, reclamação ou ouvidoria, e não fica registrado qual regra o atendente usou.

Detalhes: [`docs/v3/problema_e_escopo.md`](docs/v3/problema_e_escopo.md).

## Solução (v3)

Um copiloto recebe a mensagem do cliente, busca os 3 trechos mais próximos nas políticas da Vereda e sugere ao atendente uma resposta **citando o ID da regra usada**. Se nenhum trecho responde, diz **"não encontrei"** em vez de inventar. Quem envia a resposta ao cliente continua sendo o atendente.

- **Base de políticas:** 40 regras fictícias em 4 documentos (tarifas, contestação de compra, prazos e cartão), uma regra por item, cada uma com ID citável (`CON-02`) e número ou condição verificável. A base tem, de propósito, **regras parecidas com números diferentes** (contestação no crédito, no débito e internacional: 90, 30 e 60 dias), que são o teste mais difícil da busca.
- **Busca:** cada item vira um vetor com o `gemini-embedding-2` e fica numa coleção do **Chroma** com distância por cosseno. Os vetores são calculados pelo nosso código e entregues prontos: o Chroma nunca escolhe o modelo (o padrão dele é pensado para inglês).
- **Resposta em JSON:** o **Gemini 3.1 Flash-Lite** recebe a mensagem e os 3 trechos e devolve `encontrou`, `resposta` e `ids_citados`.
- **Conferência da citação em código, não no prompt:** a resposta é marcada como **inválida** quando cita um ID que não recebeu, quando afirma uma regra sem citar nenhum ID ou quando diz "não encontrei" citando regra. A resposta inválida aparece ao atendente com o aviso "citação inválida, não usar".
- **Provedor isolado e testável:** a função de embeddings e a de resposta entram como parâmetros; os testes usam funções de mentira, sem gastar API.

## Diagrama

```mermaid
flowchart LR
    subgraph Indexação [uma vez]
        P[(4 políticas<br/>40 itens com ID)] --> L[ler_politicas<br/>1 item = 1 trecho]
        L --> V1[gemini-embedding-2<br/>title + text]
        V1 --> C[(Chroma<br/>cosseno)]
    end
    M([Mensagem do cliente]) --> V2[gemini-embedding-2<br/>question answering]
    V2 --> B[buscar_trechos<br/>top-3]
    C --> B
    B --> R[responder<br/>Gemini 3.1 Flash-Lite<br/>JSON]
    R --> K{conferir_citacao<br/>em código}
    K -->|válida| A([Sugestão + ID citado<br/>para o atendente])
    K -->|inválida| X([Aviso: citação inválida,<br/>não usar])
    R -->|nenhum trecho responde| N([não encontrei])
```

## Demonstração

![Prumo v3 no terminal: uma pergunta com política e citação, uma sem política com "não encontrei" e uma de regras parecidas](docs/v3/prumo_v3.gif)

## Como rodar (Mac)

```bash
git clone https://github.com/DavidChange/prumo.git
cd prumo
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt

# Chave de API do Gemini (crie em aistudio.google.com); o .env já é ignorado pelo Git
echo "GEMINI_API_KEY=sua_chave_aqui" > .env

# Indexar as políticas no Chroma (chama a API; a coleção não vai para o Git)
python src/v3/indexar_politicas.py

# Pedir uma sugestão de resposta
python src/v3/responder_cliente.py "quanto custa pedir o extrato impresso pelo correio?"

# Rodar as 30 perguntas de avaliação (chama a API; alguns minutos por causa do limite gratuito)
caffeinate -i python src/v3/rodar_avaliacao_rag.py

# Medir o resultado (não chama a API)
python src/v3/avaliar_respostas_rag.py

# Testes (não chamam a API)
pytest
```

As respostas da rodada de avaliação já estão em `resultados/v3/respostas.jsonl`, então o `avaliar_respostas_rag.py` roda sem chave de API.

## Resultados medidos

**Gabarito definido antes de qualquer código** (commit `7d57ade`): 24 perguntas escritas pelo David **sem ver o prompt**, na voz do cliente ("ja tirei dinheiro no caixa 4 vezes esse mes, se eu sacar de novo paga quanto?"), 18 com resposta na base e 6 sem; e 6 pegadinhas escritas pelo Claude, mirando as regras parecidas, reportadas à parte.

| Perguntas do David | Resultado |
|---|---|
| Busca: trecho certo entre os 3 primeiros | 17 de 18 |
| Busca: trecho certo em 1º lugar | 17 de 18 |
| Citação válida com o ID esperado | 17 de 18 |
| Resposta fiel à política (leitura humana) | 16 de 18 |
| Sem resposta na base: "não encontrei" | 6 de 6 |
| **Respostas certas e utilizáveis** | **22 de 24** |

- **P10, falha de busca com saída segura:** "quanto tempo vocês demoram para dar o resultado?" de uma compra contestada. A regra certa (análise em 45 dias) ficou fora do top-3, que foi ocupado por três regras de "prazo para contestar". O copiloto disse "não encontrei" em vez de usar um prazo errado.
- **P13, valor certo com condição errada:** "como o dano foi causado **pelo uso**, a segunda via custa R$ 15,00"; a regra diz "dano causado **pelo cliente**". A conferência automática não pegou, porque o número estava certo; a leitura humana pegou.
- **Perguntas sem resposta com uma regra vizinha no top-3** (parcelamento da fatura com a regra do rotativo; valor máximo de Pix com a regra de tarifa do Pix): o modelo não usou a regra vizinha.
- **Pegadinhas do Claude:** 6 de 6 em todas as medidas. Não entram no número principal, porque foram escritas por quem escreveu as políticas e o prompt.
- **Chamadas à API:** 60 (2 por pergunta), no nível gratuito. **Testes:** 135, sem chamar a API.

Detalhes: [`docs/v3/resultados_avaliacao.md`](docs/v3/resultados_avaliacao.md).

**Valor estimado:** o ganho é o tempo do atendente que hoje para para pesquisar uma regra (5 a 15 minutos, 2 a 3 vezes por dia, pela experiência de 3 anos em atendimento bancário). Com premissas que são estimativas e hipóteses, a v3 libera de 2 a 12 minutos por pergunta e se paga a partir de cerca de 14 atendentes no cenário mais conservador; a API custa cerca de US$ 0,30 por 1.000 perguntas. O tempo do cliente esperando e o custo de uma regra errada não entram na conta. Ver [`docs/v3/estimativa_de_valor.md`](docs/v3/estimativa_de_valor.md).

## Limitações

- **O erro mais perigoso é a citação certa com a condição errada (P13).** A conferência em código garante que existe uma regra por trás da resposta, não que a resposta a repetiu fielmente. Por isso o atendente confere número e condição contra o trecho antes de enviar.
- **Base pequena, limpa e escrita para ser citável:** 40 regras curtas, sem contradições, versões antigas ou exceções espalhadas. Transformar normativos reais nesse formato é o maior trabalho de uma implantação.
- **Quem escreveu as perguntas leu as políticas:** um cliente real não conhece os títulos das regras.
- **Conferência automática grosseira:** confere ID e números, não a condição. A leitura humana continua necessária.
- **"Não encontrei" decidido pelo modelo, não por um limite de distância:** funcionou nas 6 perguntas sem resposta, mas uma regra muito parecida no top-3 pode levar a uma resposta errada.
- **Uma rodada só e amostra pequena:** a variação entre rodadas não foi medida; com 18 perguntas com resposta, cada erro vale 5,6 pontos.
- **Nível gratuito da API:** o Google usa os dados enviados. Aceitável só porque os dados são fictícios; com mensagens reais de clientes, só o nível pago e com dados pessoais mascarados.
- **Mensagem escrita pelo cliente:** pode tentar manipular o modelo. A defesa específica fica para a v4.

## Documentos da v3

- [Problema e escopo fechado](docs/v3/problema_e_escopo.md)
- [Resultados da avaliação](docs/v3/resultados_avaliacao.md)
- [Estimativa de valor](docs/v3/estimativa_de_valor.md)
- [Plano de implantação](docs/v3/plano_de_implantacao.md)
- [Material de treinamento](docs/v3/material_de_treinamento.md)
- [Políticas da Vereda](data/v3/politicas/) e [gabarito](data/v3/gabarito_v3.json)
- [Devlog](docs/devlog.md)

## Próximos passos

- **P10:** testar mais trechos na busca (k = 5) e títulos mais completos, medindo com perguntas novas, não com as que falharam.
- **P13:** reforçar no prompt que as condições da regra são copiadas como estão, e medir com perguntas novas.
- **Perguntas de quem não leu a base**, para medir com mensagens mais próximas das reais.
- **v4:** registro de custo, latência e de cada etapa (LangFuse) e defesa contra prompt injection, agora com mensagens escritas por clientes.
- **v5:** um agente que decide entre consultar o banco (v2) e as políticas (v3), usando o tema classificado na v1.
