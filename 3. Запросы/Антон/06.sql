-- Задание 06 (сложность 6/10)
-- Для каждого плейлиста, в котором хотя бы 10 ремиксов и больше 5 различных
-- исполнителей, выведи название, количество ремиксов, количество различных
-- исполнителей, суммарное число лайков на эти ремиксы и среднее число
-- просмотров на ремикс, округлённое до одного знака после запятой.
-- Столбцы: title, remixes, singers, likes, avg_views.
-- Сортировка: singers по убыванию, remixes по убыванию, title по возрастанию.
-- Ограничение: 10 строк.
-- Напиши один SELECT-запрос ниже.

WITH remix_stats AS (
    SELECT
        r.id,
        r.singer_id,
        COALESCE(l.cnt, 0) AS likes,
        COALESCE(v.cnt, 0) AS views
    FROM remixes r
    LEFT JOIN (SELECT remix_id, COUNT(*) AS cnt FROM likes GROUP BY remix_id) l
        ON l.remix_id = r.id
    LEFT JOIN (SELECT remix_id, COUNT(*) AS cnt FROM views GROUP BY remix_id) v
        ON v.remix_id = r.id
)
SELECT
    p.title,
    count(DISTINCT rs.id) as remixes,
    count(DISTINCT rs.singer_id) as singers,
    sum(rs.likes) as likes,
    round(sum(rs.views)::numeric / count(DISTINCT rs.id), 1) AS avg_views
FROM playlists as p
JOIN playlist_remix as pr ON p.id = pr.playlist_id
JOIN remix_stats as rs ON pr.remix_id = rs.id
GROUP BY p.id, p.title
HAVING count(DISTINCT rs.id) >= 10
   and count(DISTINCT rs.singer_id) > 5
ORDER BY singers DESC, remixes DESC, p.title
LIMIT 10