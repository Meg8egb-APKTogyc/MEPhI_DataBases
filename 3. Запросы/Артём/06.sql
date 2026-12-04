-- Задание 06 (среднее)
-- Найди все комментарии к ремиксу с id = 4: выведи текст комментария,
-- дату его создания и имя пользователя, который его оставил.
-- Ожидаемые столбцы: text, created_at, name.
-- Напиши один SELECT-запрос ниже.

SELECT
    text,
    created_at,
    users.name AS name
FROM comments
JOIN users ON users.id = comments.user_id
WHERE comments.remix_id = 4;
