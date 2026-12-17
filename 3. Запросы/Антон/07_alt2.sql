-- Задание 07, альтернативный вариант 2 (LEFT JOIN ... IS NULL)
-- Реши ту же задачу, что и в 07.sql, но другим способом.
-- Найди пользователей, у которых есть хотя бы один лайк и нет ни одного
-- ремикса, который они одновременно лайкнули и прокомментировали.
-- Выведи name, likes, comments, total.
-- Сортировка: total по убыванию, name по возрастанию.
-- Ограничение: 15 строк.
-- Рекомендуемый приём: LEFT JOIN с подзапросом пересечения и проверкой IS NULL.
-- Напиши один SELECT-запрос ниже.

SELECT
    u.name as name,
    l.cnt as likes,
    COALESCE(c.cnt, 0) as comments,
    l.cnt + COALESCE(c.cnt, 0) as total
FROM users u
JOIN (
    SELECT user_id, COUNT(*) AS cnt
    FROM likes
    GROUP BY user_id
) l ON l.user_id = u.id
LEFT JOIN (
    SELECT user_id, COUNT(*) AS cnt
    FROM comments
    GROUP BY user_id
) c ON c.user_id = u.id
LEFT JOIN (
    SELECT DISTINCT l2.user_id
    FROM likes l2
    JOIN comments c2 ON c2.user_id  = l2.user_id
        AND c2.remix_id = l2.remix_id
) x ON x.user_id = u.id
WHERE x.user_id IS NULL
ORDER BY total DESC, name
LIMIT 15;