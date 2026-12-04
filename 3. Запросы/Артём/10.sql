-- Задание 10 (сложное)
-- Найди пользователей, которые оставили более 5 комментариев, и выведи
-- их имена и общее количество написанных ими комментариев.
-- Ожидаемые столбцы: name, comments_count.
-- Напиши один SELECT-запрос ниже.

SELECT
    users.name,
    COUNT(*) AS comments_count
FROM users
JOIN comments ON comments.user_id = users.id
GROUP BY users.name, users.id
HAVING COUNT(*) > 5;
