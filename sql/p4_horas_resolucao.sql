-- Pergunta 4 da v0 (parte SQL): horas corridas entre abertura e resolução de cada ticket resolvido.
-- julianday() transforma a data em número de dias; a diferença vezes 24 dá horas.
-- A mediana por tema é calculada no pandas (src/p4_mediana_resolucao.py), porque o SQLite não tem mediana.
-- Sem ROUND aqui: arredondar antes de calcular a mediana distorce o resultado; o arredondamento é feito só no final, no Python.
SELECT ticket_id,
       tema,
       (julianday(data_resolucao) - julianday(data_abertura)) * 24 AS horas
FROM tickets
WHERE status = 'resolvido'
ORDER BY tema, ticket_id;
