-- Задание 02 (сложность 2/10)
-- Для каждого пользователя, у которого есть хотя бы один лайк и хотя бы один
-- комментарий, выведи имя, количество лайков, количество комментариев и
-- отношение лайков к комментариям, округлённое до двух знаков после запятой.
-- Столбцы: name, likes, comments, ratio.
-- Сортировка: ratio по убыванию, likes по убыванию, name по возрастанию.
-- Ограничение: 10 строк.
-- Напиши один SELECT-запрос ниже.

SELECT
    name,
    l.cnt as likes,
    c.cnt as comments,
    round(l.cnt::numeric / c.cnt::numeric, 2) as ratio
FROM users
LEFT JOIN (
    SELECT
        user_id,
        count(*) as cnt
    FROM likes
    GROUP BY user_id
) l on users.id = l.user_id
LEFT JOIN (
    SELECT
        user_id,
        count(*) as cnt
    FROM comments
    GROUP BY user_id
) c on users.id = c.user_id
WHERE l.cnt > 0 and c.cnt > 0
ORDER BY ratio DESC, likes DESC, name
LIMIT 10;