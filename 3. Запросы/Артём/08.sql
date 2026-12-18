-- Задание 08 (сложное)
-- Для каждого ремикса, в котором есть ветка комментариев глубиной хотя бы 2
-- (корень -> ответ -> ответ на ответ), выведи:
--   - название ремикса (remixes.preview),
--   - общее число комментариев к этому ремиксу,
--   - число глубоких комментариев (глубина >= 2),
--   - максимальную глубину ветки (корень = 0).
-- Ожидаемые столбцы: remix_title, total_comments, deep_comments, max_depth.
-- Сортировка: max_depth по убыванию, deep_comments по убыванию,
-- remix_title по возрастанию.
-- Ограничение: 10 строк.
-- Напиши один SELECT-запрос ниже.
WITH RECURSIVE my_cte AS (
    SELECT
        comments.id,
        comments.remix_id,
        0 as depth
    FROM comments
    WHERE comments.parent_id IS NULL

    UNION ALL

    SELECT
        comments.id,
        comments.remix_id,
        my_cte.depth + 1 as depth
    FROM comments
    JOIN my_cte ON comments.parent_id = my_cte.id
)

SELECT
    remixes.title as remix_title,
    count(*) as total_comments,
    count(*) FILTER (WHERE my_cte.depth >= 2) as deep_comments,
    max(my_cte.depth) as max_depth
FROM my_cte
JOIN remixes ON remixes.id = my_cte.remix_id
GROUP BY remixes.id
HAVING max(my_cte.depth) >= 2
ORDER BY max_depth DESC, deep_comments DESC, remix_title
LIMIT 10;