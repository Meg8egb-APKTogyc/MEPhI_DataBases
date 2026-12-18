-- Задание 06 (среднее)
-- Для каждого пользователя, у которого есть хотя бы один публичный
-- плейлист (is_public = true), выведи имя пользователя, количество его
-- публичных плейлистов и среднее количество ремиксов в одном публичном
-- плейлисте, округлённое до одного знака после запятой.
-- Плейлисты без ремиксов считаются как 0 ремиксов.
-- Ожидаемые столбцы: name, public_playlists, avg_remixes.
-- Сортировка: avg_remixes по убыванию, name по возрастанию.
-- Ограничение: 10 строк.
-- Напиши один SELECT-запрос ниже.

SELECT
    users.name as name,
    count(DISTINCT playlists.id) as public_playlists,
    round(count(playlist_remix.remix_id)::numeric / count(DISTINCT playlists.id), 2) as avg_remixes
FROM users
JOIN playlists ON users.id = playlists.user_id
LEFT JOIN playlist_remix ON playlists.id = playlist_remix.playlist_id
WHERE playlists.is_public = true
GROUP BY users.id, users.name
ORDER BY avg_remixes DESC, name
LIMIT 10;