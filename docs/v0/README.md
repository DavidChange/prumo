# Prumo v0 — Base de dados e indicadores de atendimento

> Versão concluída em 10/12/2026. Dados fictícios. Resumo no [README principal](../../README.md).

## Problema

A gestão de atendimento cobra dois indicadores: **prazo (SLA)** e **reclamação repetida (reincidência)**. Na Vereda, os chamados ficam em arquivos CSV exportados do sistema de tickets, e a supervisão monta os números à mão em planilha. Isso toma tempo, depende de quem faz a conta e não mostra com clareza onde o prazo estoura nem quais temas fazem o cliente voltar.

Detalhes: [`docs/v0/problema_e_escopo.md`](problema_e_escopo.md).

## Solução (v0)

Um script carrega o CSV de chamados num banco SQLite, com conferências, e consultas SQL padronizadas respondem a 6 perguntas de negócio:

1. Volume por tema
2. Volume por semana
3. Fila por status e prioridade
4. Tempo mediano de resolução por tema (mediana calculada no pandas)
5. Porcentagem fora do SLA por tema (alta 24h, média 48h, baixa 72h, em horas corridas)
6. Reincidência: clientes que voltaram no mesmo tema em até 30 dias, e a taxa por tema

## Diagrama

```mermaid
flowchart LR
    A[Sistema de chamados] -->|exporta| B[data/tickets.csv]
    B --> C[src/carregar_banco.py<br/>--data-corte]
    C -->|confere linhas e vazios| D[(data/prumo.db<br/>tickets + parametros)]
    D --> E[sql/p1 a p6<br/>consultas SQL]
    D --> F[src/p4_mediana_resolucao.py<br/>mediana no pandas]
    E --> G[6 respostas para a supervisão]
    F --> G
```

## Demonstração

![Prumo v0 rodando no terminal: carga do CSV, pergunta 5 (fora do SLA) e pergunta 4 (mediana de resolução)](prumo_v0.gif)

## Como rodar (Mac)

```bash
git clone https://github.com/DavidChange/prumo.git
cd prumo
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt

# Carregar o CSV no banco (a data de corte é obrigatória)
python src/carregar_banco.py --data-corte "2026-11-30 23:59:59"

# Exemplo: pergunta 5 (fora do SLA por tema)
sqlite3 -header -column data/prumo.db < sql/p5_fora_do_sla.sql

# Pergunta 4 (mediana de resolução por tema)
python src/p4_mediana_resolucao.py
```

As demais perguntas seguem o mesmo comando do `sqlite3`, trocando o arquivo em `sql/`.

## Resultados medidos (dados fictícios: 200 chamados, 01/09 a 30/11/2026)

| Pergunta | Resultado |
|---|---|
| Volume por tema | pix 72, cartao 53, conta 42, contestacao_fraude 33 |
| Volume por semana | média de 15,5 nas 12 semanas completas (mínimo 10, máximo 19) |
| Fila | 8 abertos de 200 (4%) |
| Mediana de resolução | conta 24,4h · pix 17,6h · cartao 15,6h · contestacao_fraude 12,3h |
| Fora do SLA | 17,9% no total (35 de 196) · conta 22,0% · pix 19,7% · contestacao_fraude 18,2% · cartao 11,8% |
| Reincidência (por cliente) | conta 17,1% · pix 10,3% · cartao 8,7% · contestacao_fraude 3,4% |

**Achado principal:** nesses dados, **conta** lidera as três medidas de problema. É o tema mais lento, com mais chamados fora do SLA e com mais clientes que voltam. É por onde a supervisão começaria.

**Como os números foram conferidos:** cada consulta foi comparada com um oráculo de casos plantados no gerador de dados ([`data/casos_plantados.md`](../../data/casos_plantados.md)) e, nas perguntas 5 e 6, também com um cálculo independente em pandas feito direto do CSV.

**Valor estimado:** R$ 13.440 a R$ 26.160 por ano em tempo liberado da supervisão. A premissa mais fraca, as horas gastas hoje na planilha, é hipótese. Ver [`docs/v0/estimativa_de_valor.md`](estimativa_de_valor.md).

## Limitações

- **Dados fictícios.** O dataset foi gerado com casos plantados para testar as consultas. Os padrões encontrados mostram que as consultas funcionam, não dizem nada sobre uma operação real.
- **Horas corridas.** Tempo de resolução e SLA contam noites, fins de semana e feriados. Uma planilha que use horário comercial vai dar números diferentes.
- **Reincidência subestimada no fim do período.** Clientes atendidos nos últimos 30 dias ainda não tiveram tempo de voltar.
- **Semanas incompletas.** A primeira e a última semana do período têm menos dias.
- **Média acima da mediana em todos os temas**, inclusive em conta, que não tem caso extremo plantado. Os casos extremos aumentam a diferença, mas não a explicam sozinhos.
- **Não é autosserviço.** A v0 roda no terminal, e um supervisor não conseguiria usá-la sozinho. O plano de implantação prevê a rotina feita em dupla no piloto.
- **Sem testes automatizados.** As conferências estão dentro dos scripts e nos comentários das consultas. Testes com pytest entram na v1.
- **Valor estimado com hipóteses**, não medido.

## Documentos da v0

- [Problema e escopo fechado](problema_e_escopo.md)
- [Estimativa de valor](estimativa_de_valor.md)
- [Plano de implantação](plano_de_implantacao.md)
- [Material de treinamento](material_de_treinamento.md)
- [Devlog](../devlog.md)

