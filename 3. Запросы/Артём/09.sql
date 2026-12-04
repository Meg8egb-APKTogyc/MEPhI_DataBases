-- Задание 09 (сложное)
-- Для каждого ремикса выведи его название, а также количество лайков
-- и количество просмотров, которые он собрал.
-- Ожидаемые столбцы: title, likes_count, views_count.
-- Напиши один SELECT-запрос ниже.

SELECT
    remixes.preview AS title,
    (SELECT COUNT(*) FROM likes WHERE likes.remix_id = remixes.id) AS likes_count,
    (SELECT COUNT(*) FROM views WHERE views.remix_id = remixes.id) AS views_count
FROM remixes;
