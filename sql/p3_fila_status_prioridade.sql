-- Pergunta 3 da v0: quantos tickets estão abertos vs. resolvidos, por prioridade?
-- O CASE ordena por urgência (alta, media, baixa), e não em ordem alfabética.
-- Conferência 1: a soma dos totais deve ser igual a SELECT COUNT(*) FROM tickets;
-- Conferência 2: a soma dos abertos deve ser igual a SELECT COUNT(*) FROM tickets WHERE data_resolucao IS NULL;
-- Conferência 3 (oráculo): SELECT ticket_id, prioridade FROM tickets WHERE status = 'aberto' ORDER BY ticket_id;
--   deve listar os 7 abertos de data/casos_plantados.md com a prioridade certa.
SELECT prioridade, status, COUNT(*) AS total
FROM tickets
GROUP BY prioridade, status
ORDER BY CASE prioridade
           WHEN 'alta' THEN 1
           WHEN 'media' THEN 2
           WHEN 'baixa' THEN 3
         END,
         status;
