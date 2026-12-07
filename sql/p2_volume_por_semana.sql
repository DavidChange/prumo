-- Pergunta 2 da v0: qual o volume de tickets abertos por semana?
-- A semana começa na segunda-feira (ISO 8601) e é identificada pela data dessa segunda.
-- date(x, '-6 days', 'weekday 1') devolve a segunda-feira da semana de x.
-- Atenção: a primeira semana (2026-08-31) e a última (2026-11-30) estão incompletas.
-- Conferência: a soma dos totais deve ser igual a SELECT COUNT(*) FROM tickets;
-- e uma semana deve bater com COUNT(*) usando BETWEEN do primeiro ao último segundo dela.
SELECT date(data_abertura, '-6 days', 'weekday 1') AS semana_inicio,
       COUNT(*) AS total
FROM tickets
GROUP BY semana_inicio
ORDER BY semana_inicio;
