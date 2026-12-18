-- Задание 04 (среднее)
-- Для каждого альбома, к которому привязан хотя бы один ремикс,
-- выведи название альбома, общее количество ремиксов в нём и количество
-- различных исполнителей (singer_id), чьи ремиксы попали в этот альбом.
-- Ожидаемые столбцы: album_title, remixes_count, singers_count.
-- Сортировка: remixes_count по убыванию, album_title по возрастанию.
-- Ограничение: 10 строк.
-- Напиши один SELECT-запрос ниже.

SELECT
    albums.title as album_title,
    count(*) as remixes_count,
    count(DISTINCT remixes.singer_id) as singers_count
FROM albums
JOIN remixes ON albums.id = remixes.album_id
GROUP BY albums.id, albums.title
ORDER BY remixes_count DESC, album_title 
LIMIT 10;