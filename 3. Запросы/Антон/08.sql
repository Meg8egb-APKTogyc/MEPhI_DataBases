-- Задание 08 (сложность 8/10)
-- Найди пары различных пользователей, которые лайкнули как можно больше одних
-- и тех же ремиксов. Каждая пара должна встречаться один раз: user_a.id <
-- user_b.id. Выведи имена двух пользователей и число общих лайков.
-- Столбцы: user_a, user_b, common_likes.
-- Сортировка: common_likes по убыванию, user_a по возрастанию, user_b по
-- возрастанию.
-- Ограничение: 15 строк.
-- Напиши один SELECT-запрос ниже.

SELECT
    u1.name as user_a,
    u2.name as user_b,
    (
        SELECT COUNT(*)
        FROM (
            SELECT remix_id
            FROM likes
            WHERE user_id IN (u1.id, u2.id)
            GROUP BY remix_id
            HAVING COUNT(DISTINCT user_id) = 2
        ) t
    ) AS common_likes
FROM users as u1
CROSS JOIN users as u2
WHERE u1.id < u2.id
ORDER BY common_likes DESC, user_a, user_b
LIMIT 15