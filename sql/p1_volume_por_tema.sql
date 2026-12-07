-- Pergunta 1 da v0: quantos tickets chegam por tema?
-- Conferência: a soma dos totais deve ser igual a SELECT COUNT(*) FROM tickets;
-- e o total de um tema deve bater com SELECT COUNT(*) FROM tickets WHERE tema = '<tema>';
SELECT tema, COUNT(*) AS total
FROM tickets
GROUP BY tema
ORDER BY total DESC;
