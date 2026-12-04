-- Задание 07 (среднее)
-- Выведи топ-5 ремиксов из таблицы chart: название ремикса, его место
-- (place) и количество просмотров (views).
-- Ожидаемые столбцы: title, place, views.
-- Напиши один SELECT-запрос ниже.

SELECT
    remixes.preview AS title,
    chart.place AS place,
    chart.views AS views
FROM chart
JOIN remixes ON chart.remix_id = remixes.id
ORDER BY place
LIMIT 5;
