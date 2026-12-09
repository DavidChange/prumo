# v0 — Material de treinamento (supervisão de atendimento da Vereda)

> A Vereda é fictícia. Este material é para os supervisores que vão usar a v0 do Prumo no piloto. Leitura de 10 minutos. A v0 roda no terminal; por isso, no piloto, a rotina é feita em dupla com o responsável técnico até você conseguir fazê-la sozinho.

## 1. O que o Prumo faz por você

Toda semana, você exporta os chamados do sistema em CSV. O Prumo lê esse arquivo e responde 6 perguntas, sempre do mesmo jeito:

| # | Pergunta | Para que serve |
|---|---|---|
| 1 | Quantos chamados chegaram por tema? | Ver onde está o volume |
| 2 | Quantos chamados chegaram por semana? | Ver se o volume está subindo ou caindo |
| 3 | Quantos estão abertos e resolvidos, por prioridade? | Ver o tamanho da fila |
| 4 | Quanto tempo leva para resolver, por tema? | Ver qual tema é mais lento |
| 5 | Qual porcentagem ficou fora do prazo (SLA), por tema? | Ver onde o prazo estoura |
| 6 | Quais clientes voltaram com o mesmo problema em até 30 dias? | Ver o que não foi resolvido de verdade |

O Prumo só lê o CSV. Ele não muda nada no sistema de chamados.

## 2. Rotina semanal (cerca de 30 minutos)

**Passo 1 — Exportar o CSV.** Exporte os chamados do período e salve o arquivo como `data/tickets.csv`, na pasta do Prumo, substituindo o anterior.

**Passo 2 — Anotar a data e a hora da exportação.** Essa é a data de corte: é contra ela que o Prumo mede quanto tempo os chamados abertos já esperaram. Você vai digitá-la no passo 4, no formato `AAAA-MM-DD HH:MM:SS` (exemplo: `2026-12-07 18:00:00`).

**Passo 3 — Abrir o terminal na pasta do Prumo e ativar o ambiente:**

```
cd ~/Projetos/prumo
source .venv/bin/activate
```

O início da linha deve mostrar `(.venv)`.

**Passo 4 — Carregar o banco**, com a data do passo 2 entre aspas:

```
python src/carregar_banco.py --data-corte "2026-12-07 18:00:00"
```

Confira duas linhas da saída:
- `Linhas no CSV` e `Linhas na tabela tickets` devem ter o **mesmo número**.
- `Data de corte gravada em parametros` deve mostrar a data do passo 2.

**Passo 5 — Rodar as perguntas.** Cada pergunta é um comando. Exemplo, a pergunta 5:

```
sqlite3 -header -column data/prumo.db < sql/p5_fora_do_sla.sql
```

Para as outras, troque o nome do arquivo: `p1_volume_por_tema.sql`, `p2_volume_por_semana.sql`, `p3_fila_status_prioridade.sql`, `p6a_reincidentes.sql` e `p6b_taxa_reincidencia.sql`. A pergunta 4 usa outro comando:

```
python src/p4_mediana_resolucao.py
```

**Passo 6 — Conferir antes de usar** (seção 4).

## 3. Como ler os resultados

- **Semanas incompletas (pergunta 2):** a primeira e a última semana do período podem ter menos dias. Um número baixo nelas não é queda de volume.
- **Mediana, e não média (pergunta 4):** a mediana mostra o tempo típico. Poucos chamados muito demorados puxam a média para cima; por isso a média aparece ao lado, só para comparação.
- **Horas corridas (perguntas 4 e 5):** o tempo conta noites, fins de semana e feriados. Se a sua planilha usa horário comercial, os números vão ser diferentes, e isso não é erro.
- **Fora do SLA (pergunta 5):** os prazos são alta 24h, média 48h e baixa 72h. Chamados abertos que ainda estão dentro do prazo não entram na conta.
- **Reincidência (pergunta 6):** conta clientes, não chamados. Um cliente que voltou três vezes conta uma vez. No fim do período a taxa sai mais baixa do que a real, porque os clientes mais recentes ainda não tiveram 30 dias para voltar.

## 4. Conferência: não use um número sem conferir

Uma consulta errada não dá mensagem de erro: devolve um número que parece certo. Toda semana, antes de levar os números para a gestão:

1. **Total:** a soma dos chamados da pergunta 1 deve ser igual a `Linhas no CSV` do passo 4.
2. **Abertos:** os abertos da pergunta 3 devem bater com os abertos que você vê no sistema de chamados.
3. **Amostra:** escolha 2 ou 3 chamados que você conhece (um resolvido fora do prazo, um cliente que voltou) e confira se aparecem onde deveriam.
4. **Durante o piloto:** compare com a planilha manual. Cada diferença precisa ter explicação (por exemplo, horas corridas contra horário comercial).

Se algo não bater, não use o número. Avise o responsável técnico.

## 5. Se der erro

| O que aparece | O que fazer |
|---|---|
| `command not found: python` ou falta o `(.venv)` | Refaça o passo 3 (`source .venv/bin/activate`) |
| `the following arguments are required: --data-corte` | Faltou a data no comando. Repita o passo 4 com `--data-corte` e a data do passo 2 |
| `Data de corte inválida` | A data foi digitada em outro formato (por exemplo, `07/12/2026`). Use `AAAA-MM-DD HH:MM:SS`, entre aspas |
| `Conferência falhou (total de linhas)` | O CSV pode ter vindo incompleto ou com outro formato. Exporte de novo; se repetir, avise o responsável técnico |
| `no such table: parametros` ou `no such table: tickets` | O banco não foi carregado. Rode o passo 4 antes das perguntas |
| `Conferência falhou (oráculo ...)` | A conferência dos dados de teste está ligada. Avise o responsável técnico para desligar (`CONFERIR_ORACULO = False`) |
| Um número muito diferente da semana anterior | Confira a data de corte (passos 2 e 4) e faça a conferência da seção 4 antes de usar |

## 6. Cuidados com os dados

- O CSV real tem dados de clientes. Ele fica só no computador corporativo e **nunca** vai para o GitHub, e-mail pessoal ou pendrive.
- Não mande prints com nomes ou identificadores de clientes fora da operação.

## 7. Autoteste (responda depois da primeira semana)

1. Qual linha da saída do passo 4 mostra que o CSV foi carregado inteiro?
2. Por que o tempo de resolução do Prumo pode ser maior que o da sua planilha?
3. Um cliente abriu 3 chamados de Pix em 20 dias. Quantas vezes ele conta na taxa de reincidência de Pix?
4. O que fazer se um número parecer estranho?

**Respostas:** 1. `Linhas no CSV` igual a `Linhas na tabela tickets`. 2. Porque o Prumo conta horas corridas, inclusive noites e fins de semana. 3. Uma vez. 4. Não usar o número, conferir a data de corte e fazer a conferência da seção 4; se continuar estranho, avisar o responsável técnico.
