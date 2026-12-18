-- Задание 03 (простое)
-- Раздели записи таблицы chart на три категории по месту (place):
--   'top_10'  — если place <= 10
--   'top_50'  — если place <= 50
--   'rest'    — для остальных мест
-- Учитывай только записи с views > 0.
-- Для каждой категории выведи:
--   название категории (category),
--   количество записей (cnt),
--   максимальное число просмотров (max_views),
--   минимальное число просмотров (min_views).
-- Ожидаемые столбцы: category, cnt, max_views, min_views.
-- Сортировка: cnt по убыванию, category по возрастанию.
-- Ограничение: 5 строк.
-- Напиши один SELECT-запрос ниже.

SELECT
    CASE
        WHEN place <= 10 THEN 'top_10'
        WHEN place <= 50 THEN 'top_50'
        ELSE 'rest'
    END as category,
    count(*) as cnt,
    max(views) AS max_views,
    min(views) AS min_views
FROM chart
WHERE views > 0
GROUP BY 1
ORDER BY cnt DESC, category ASC
LIMIT 5;