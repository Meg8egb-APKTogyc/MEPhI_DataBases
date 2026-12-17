-- Задание 04 (сложность 4/10)
-- Для каждого исполнителя посчитай количество его ремиксов и суммарное число
-- просмотров этих ремиксов. Выведи ранг по суммарным просмотрам (RANK,
-- одинаковые значения получают одинаковый ранг), имя, количество ремиксов и
-- суммарные просмотры.
-- Столбцы: rnk, name, remixes, total_views.
-- Сортировка: total_views по убыванию, name по возрастанию.
-- Ограничение: 10 строк.
-- Напиши один SELECT-запрос ниже.

SELECT
    RANK() OVER (ORDER BY COALESCE(sum(cnt_views), 0) DESC) as rnk,
    singers.name,
    COUNT(DISTINCT remixes.id)  as remixes,
    COALESCE(sum(cnt_views), 0) as total_views
FROM singers
LEFT JOIN remixes ON singers.id = remixes.singer_id
LEFT JOIN (
    SELECT
        count(*) as cnt_views,
        remix_id
    FROM views
    GROUP BY remix_id
) rv ON remixes.id = rv.remix_id
GROUP BY singers.id, singers.name
ORDER BY total_views DESC, singers.name
LIMIT 10