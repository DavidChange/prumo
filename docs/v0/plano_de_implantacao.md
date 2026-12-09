# v0 — Plano de implantação (Vereda)

> A Vereda é fictícia. Este plano descreve como a v0 seria colocada em uso numa operação real, quem participa, o que precisa estar pronto antes e como saber se deu certo.

## 1. O que será implantado

A v0 do Prumo: um script que carrega o CSV de chamados num banco SQLite e as consultas que respondem às 6 perguntas de negócio (volume por tema, volume por semana, fila, tempo de resolução, fora do SLA e reincidência).

**Quem usa:** os 2 supervisores de atendimento da Vereda, uma vez por semana, no próprio computador.
**O que não muda:** o sistema de chamados continua o mesmo. O Prumo só lê o CSV exportado dele; não grava nada de volta.

## 2. Pessoas envolvidas

| Papel | Quem (na Vereda fictícia) | Responsabilidade |
|---|---|---|
| Patrocinador | Gerente de atendimento | Aprovar o piloto, liberar tempo dos supervisores, decidir a expansão |
| Usuários | 2 supervisores de atendimento | Exportar o CSV, rodar o Prumo, conferir e usar os números |
| TI | Analista de TI | Instalar o Python no computador dos supervisores e confirmar o formato do CSV exportado |
| Responsável técnico | David (implantação) | Preparar o ambiente, treinar, acompanhar o piloto e corrigir problemas |

## 3. Pontos para usar dados reais

Ao revisar o código da v0 para este plano, apareceram três pontos que funcionavam com os dados fictícios, mas impediam o uso com dados reais. Dois já foram corrigidos na v0:

1. **Data de corte (corrigido).** A data que `sql/p5_fora_do_sla.sql` usa como "hoje" estava escrita na consulta. Agora o `src/carregar_banco.py` grava a data na tabela `parametros` (constante `DATA_CORTE`), e a consulta lê de lá. Na implantação, `DATA_CORTE` deve ser a data e hora da exportação do CSV. Receber essa data como argumento ao rodar o script fica como próximo passo.
2. **Conferência do oráculo (corrigido).** `src/p4_mediana_resolucao.py` confere três casos extremos que só existem nos dados fictícios (TKT-0024, TKT-0075, TKT-0086). Agora a conferência depende da constante `CONFERIR_ORACULO`: `True` com dados fictícios (se faltar ticket, para com erro), `False` com dados reais. Mover essa conferência para testes com pytest fica para a v1.
3. **Dados reais no repositório (regra de implantação).** `data/tickets.csv` está no Git, o que é certo para dados fictícios. Um CSV real tem dados de clientes e não pode ir para o Git: precisa ficar só no computador do supervisor, fora do repositório (LGPD).

Mais um ponto de uso, não de correção:

4. **As consultas rodam no terminal.** Supervisores não usam `sqlite3` no terminal. Para o piloto, o responsável técnico roda junto com o supervisor; um comando único que rode as 6 consultas fica como próximo passo.

## 4. Fases

### Fase 0 — Preparação (1 semana)
- Ajustar `DATA_CORTE` para a data da exportação, mudar `CONFERIR_ORACULO` para `False` e tirar o CSV real do Git (pontos 1, 2 e 3 da seção 3).
- TI confirma que o CSV exportado tem as 8 colunas que a v0 exige (ver `docs/v0/problema_e_escopo.md`, seção 3).
- Medir a linha de base: quanto tempo cada supervisor gasta hoje montando os números à mão (substitui a hipótese H1 da estimativa de valor).

### Fase 1 — Piloto com 1 supervisor (2 semanas)
- O supervisor continua fazendo a planilha como sempre **e** roda o Prumo em paralelo.
- Toda semana, comparar os números das duas fontes. Cada diferença precisa ser explicada: erro do Prumo, erro da planilha ou regra diferente (por exemplo, horas corridas no Prumo e horário comercial na planilha).
- A planilha continua sendo a fonte oficial durante o piloto. Se o Prumo falhar, nada para.

### Fase 2 — Expansão para os 2 supervisores (2 semanas)
- Só começa se o piloto passar nos critérios da seção 5.
- O segundo supervisor recebe o treinamento (`docs/v0/material_de_treinamento.md`) e roda em paralelo por 1 semana.
- O patrocinador decide se a planilha manual pode ser abandonada.

### Fase 3 — Acompanhamento (4 semanas)
- Medir o tempo semanal gasto com o Prumo (substitui a hipótese H4 da estimativa de valor).
- Registrar dúvidas e erros para o material de treinamento e para as próximas versões.

## 5. Critérios de sucesso do piloto

| Critério | Meta |
|---|---|
| Números iguais aos da planilha | 100% das diferenças explicadas; nenhuma diferença por erro do Prumo sem correção |
| Tempo semanal com o Prumo | até 0,5 hora por supervisor (hipótese H4) |
| Uso | o supervisor consegue rodar o fluxo sozinho na 2ª semana |
| Uso dos números | pelo menos uma decisão da supervisão tomada a partir deles (por exemplo, revisar os chamados de conta) |

## 6. Riscos e respostas

| Risco | Resposta |
|---|---|
| O formato do CSV muda no sistema de chamados | A carga confere colunas e linhas e para com erro em vez de gravar dados errados; o responsável técnico ajusta o script (hipótese H6: 1 hora por mês) |
| Consulta devolve número plausível e errado | Comparação com a planilha no piloto; conferências por amostra a cada mudança de consulta |
| Supervisor não adota e volta para a planilha | Treinamento curto, acompanhamento nas 2 primeiras semanas e uso dos números em uma decisão real |
| Definições diferentes das da gestão (horas corridas, SLA por prioridade, janela de 30 dias) | Validar as definições com o patrocinador na Fase 0, antes do piloto |
| Dados de clientes expostos | CSV real só no computador corporativo do supervisor, fora do Git (ponto 3 da seção 3) |

## 7. Plano de volta

Durante o piloto e a expansão, a planilha manual continua existindo. Se o Prumo der problema, o supervisor usa a planilha como antes, e o problema é registrado para correção. Não há dado a desfazer: o Prumo só lê o CSV.
