-- Pergunta 5 da v0: qual a porcentagem de tickets fora do SLA por tema?
-- SLA em horas corridas: alta 24h, media 48h, baixa 72h. Fora = passou do prazo (> e não >=, porque o SLA é "até").
-- Resolvidos: horas até a resolução. Abertos: horas até a data de corte, via COALESCE.
-- A data de corte vem da tabela parametros, gravada pelo src/carregar_banco.py.
-- Abertos ainda no prazo ficam fora da conta (nem no total, nem nos "fora").
-- 100.0 com ponto evita a divisão inteira do SQLite.
-- Conferência: 196 considerados (200 menos 4 abertos no prazo) e 35 fora no total.
WITH base AS (
    SELECT ticket_id, tema, prioridade, status,
           CASE prioridade
               WHEN 'alta' THEN 24
               WHEN 'media' THEN 48
               WHEN 'baixa' THEN 72
           END AS sla_horas,
           (julianday(COALESCE(data_resolucao, (SELECT valor FROM parametros WHERE nome = 'data_corte')))
            - julianday(data_abertura)) * 24 AS horas
    FROM tickets
),
situacoes AS (
    SELECT tema,
           CASE
               WHEN horas > sla_horas THEN 'fora'
               WHEN status = 'resolvido' THEN 'dentro'
               ELSE 'aberto_no_prazo'
           END AS situacao
    FROM base
)
SELECT tema,
       COUNT(*) AS considerados,
       SUM(situacao = 'fora') AS fora,
       ROUND(100.0 * SUM(situacao = 'fora') / COUNT(*), 1) AS pct_fora
FROM situacoes
WHERE situacao <> 'aberto_no_prazo'
GROUP BY tema
ORDER BY pct_fora DESC;
