-- Задание 07 (среднее)
-- Для каждого ремиксера, у которого есть хотя бы один ремикс,
-- выведи имя ремиксера, количество его ремиксов, суммарное число лайков
-- на эти ремиксы и среднее число лайков на один ремикс, округлённое
-- до одного знака после запятой.
-- Ремиксы без лайков считаются как 0.
-- Ожидаемые столбцы: name, remixes_count, total_likes, avg_likes.
-- Сортировка: total_likes по убыванию, name по возрастанию.
-- Ограничение: 10 строк.
-- Напиши один SELECT-запрос ниже.
SELECT
    remixers.name as name,
    count(DISTINCT remixes.id) as remixes_count,
    count(likes.id) as total_likes,
    round(count(likes.id)::numeric / count(DISTINCT remixes.id), 1) as avg_likes
FROM remixers
JOIN remixes ON remixers.id = remixes.remixer_id
LEFT JOIN likes ON remixes.id = likes.remix_id
GROUP BY remixers.id, remixers.name
HAVING count(DISTINCT remixes.id) >= 1
ORDER BY total_likes DESC, name
LIMIT 10;