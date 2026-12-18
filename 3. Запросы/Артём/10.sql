-- Задание 10 (сложное)
-- Найди исполнителей (singers), в имени которых есть пробел или дефис
-- (проверка регулярным выражением), и у которых есть хотя бы один ремикс.
-- Выведи имя исполнителя, количество его ремиксов и суммарное число лайков
-- на эти ремиксы (если лайков нет — 0).
-- Ожидаемые столбцы: name, remixes_count, total_likes.
-- Сортировка: total_likes по убыванию, remixes_count по убыванию,
-- name по возрастанию.
-- Ограничение: 10 строк.
-- Напиши один SELECT-запрос ниже.
SELECT
    singers.name as name,
    count(DISTINCT remixes.id) as remixes_count,
    count(likes.id) as total_likes
FROM singers
JOIN remixes ON remixes.original_singer_id = singers.id
LEFT JOIN likes ON likes.remix_id = remixes.id
WHERE singers.name ~ '[ -]'
GROUP BY singers.id, singers.name
ORDER BY total_likes DESC, remixes_count DESC, name
LIMIT 10;
