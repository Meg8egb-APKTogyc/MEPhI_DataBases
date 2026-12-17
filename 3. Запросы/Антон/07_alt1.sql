-- Задание 07, альтернативный вариант 1 (NOT IN)
-- Реши ту же задачу, что и в 07.sql, но другим способом.
-- Найди пользователей, у которых есть хотя бы один лайк и нет ни одного
-- ремикса, который они одновременно лайкнули и прокомментировали.
-- Выведи name, likes, comments, total.
-- Сортировка: total по убыванию, name по возрастанию.
-- Ограничение: 15 строк.
-- Рекомендуемый приём: NOT IN с подзапросом пересечения.
-- Напиши один SELECT-запрос ниже.

SELECT
    u.name as name,
    l.cnt as likes,
    COALESCE(c.cnt, 0) as comments,
    l.cnt + COALESCE(c.cnt, 0)  as total
FROM users as u
JOIN (
    SELECT user_id, COUNT(*) as cnt
    FROM likes
    GROUP BY user_id
) as l ON l.user_id = u.id
LEFT JOIN (
    SELECT user_id, COUNT(*) as cnt
    FROM comments
    GROUP BY user_id
) c ON c.user_id = u.id
WHERE u.id NOT IN (
    SELECT
        DISTINCT l2.user_id
    FROM likes as l2
    JOIN comments as c2 ON l2.user_id = c2.user_id
    WHERE l2.remix_id = c2.remix_id
)
ORDER BY total DESC, name
LIMIT 15