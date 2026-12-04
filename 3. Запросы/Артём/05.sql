-- Задание 05 (среднее)
-- Выведи названия всех публичных плейлистов, а также имя пользователя,
-- который их создал.
-- Ожидаемые столбцы: title, name.
-- Напиши один SELECT-запрос ниже.

SELECT
    playlists.title AS title,
    name
FROM playlists
JOIN users ON playlists.user_id = users.id
WHERE is_public = true;
