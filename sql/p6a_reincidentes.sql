-- Pergunta 6 da v0 (parte A): quais clientes reabriram chamado no mesmo tema em até 30 dias?
-- LAG traz a abertura anterior do mesmo cliente no mesmo tema (PARTITION BY cliente_id, tema).
-- date() ignora a hora: a regra conta dias de calendário (0 a 30 = reincidente; 31 ou mais = não).
-- Conferência (oráculo): TKT-0032, TKT-0096 e TKT-0108 aparecem; TKT-0079 (31 dias) e TKT-0112 (45) não.
WITH ordenado AS (
    SELECT ticket_id, cliente_id, tema, data_abertura,
           LAG(data_abertura) OVER (
               PARTITION BY cliente_id, tema
               ORDER BY data_abertura
           ) AS abertura_anterior
    FROM tickets
)
SELECT tema, cliente_id, ticket_id,
       julianday(date(data_abertura)) - julianday(date(abertura_anterior)) AS dias
FROM ordenado
WHERE julianday(date(data_abertura)) - julianday(date(abertura_anterior)) <= 30
ORDER BY tema, cliente_id;
