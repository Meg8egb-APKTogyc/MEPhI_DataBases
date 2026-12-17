-- Задание 05 (сложность 5/10)
-- Для каждого исполнителя, у которого хотя бы 2 ремикса с Right Version в
-- названии (без учёта регистра), найди самый просматриваемый из таких ремиксов.
-- При равенстве просмотров выбери ремикс с меньшим id.
-- Выведи имя исполнителя, название ремикса, число просмотров, общее число
-- таких ремиксов этого исполнителя и категорию популярности ремикса:
-- high при views >= 300, medium при views >= 100, иначе low.
-- Столбцы: singer_name, title, views, singer_remixes, popularity.
-- Сортировка: views по убыванию, singer_name по возрастанию.
-- Ограничение: 15 строк (ожидается 13).
-- Напиши один SELECT-запрос ниже.

WITH ranked AS (
    SELECT
        s.name as singer_name,
        r.title as title,
        v.cnt as views,
        row_number() OVER (
            PARTITION BY r.singer_id
            ORDER BY COALESCE(v.cnt, 0) DESC, r.id
        ) as rn,
        count(*) OVER (
            PARTITION BY r.singer_id
        ) as singer_remixes
    FROM singers AS s
    JOIN remixes r ON s.id = r.singer_id AND r.title ~* 'right version'
    LEFT JOIN (
        SELECT
            remix_id,
            count(*) AS cnt
        FROM views
        GROUP BY remix_id
    ) v ON v.remix_id = r.id
)
SELECT
    singer_name,
    title,
    views,
    singer_remixes,
    CASE
        WHEN views >= 300 THEN 'high'
        WHEN views >= 100 THEN 'medium'
        ELSE 'low'
    END AS popularity
FROM ranked
WHERE rn = 1 and singer_remixes >= 2
ORDER BY views DESC, singer_name
LIMIT 15;