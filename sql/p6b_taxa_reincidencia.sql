-- Pergunta 6 da v0 (parte B): taxa de reincidência por tema, contando clientes (não tickets).
-- MAX(reincidiu) reduz cada cliente a uma linha por tema: 1 se reincidiu pelo menos uma vez.
-- Limitação: clientes do fim do período ainda não tiveram 30 dias para voltar; a taxa sai subestimada.
-- Conferência: a soma de reincidentes (17) é igual ao número de linhas de sql/p6a_reincidentes.sql.
WITH ordenado AS (
    SELECT ticket_id, cliente_id, tema, data_abertura,
           LAG(data_abertura) OVER (
               PARTITION BY cliente_id, tema
               ORDER BY data_abertura
           ) AS abertura_anterior
    FROM tickets
),
marcado AS (
    SELECT cliente_id, tema,
           CASE
               WHEN abertura_anterior IS NOT NULL
                AND julianday(date(data_abertura)) - julianday(date(abertura_anterior)) <= 30
               THEN 1 ELSE 0
           END AS reincidiu
    FROM ordenado
),
por_cliente AS (
    SELECT tema, cliente_id, MAX(reincidiu) AS reincidiu
    FROM marcado
    GROUP BY tema, cliente_id
)
SELECT tema,
       COUNT(*) AS clientes,
       SUM(reincidiu) AS reincidentes,
       ROUND(100.0 * SUM(reincidiu) / COUNT(*), 1) AS taxa_pct
FROM por_cliente
GROUP BY tema
ORDER BY taxa_pct DESC;
