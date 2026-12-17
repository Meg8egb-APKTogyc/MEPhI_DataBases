-- Задание 10 (сложность 10/10)
-- Для каждого месяца с 2025-01-01 по 2026-10-01 включительно выведи число
-- просмотров и лайков, накопленную сумму просмотров и скользящее среднее
-- просмотров за текущий и два предыдущих месяца, округлённое до одного знака
-- после запятой. Месяцы без данных должны давать 0.
-- Столбцы: month, views, likes, running_views, moving_avg_3m.
-- Сортировка: month по возрастанию.
-- Ожидается строк: 22.
-- Напиши один SELECT-запрос ниже.

WITH RECURSIVE months as (
    SELECT '2025-01-01'::date AS month
    UNION ALL
    SELECT (month + interval '1 month')::date
    FROM months
    WHERE month < '2026-10-01'::date
),
mv as (
    SELECT
        date_trunc('month', viewed_at)::date AS month,
        COUNT(*) AS cnt
    FROM views
    GROUP BY 1
),
ml as (
    SELECT
        date_trunc('month', created_at)::date AS month,
        COUNT(*) AS cnt
    FROM likes
    GROUP BY 1
)
SELECT
    to_char(m.month, 'YYYY-MM-DD') AS month,
    COALESCE(mv.cnt, 0) as views,
    COALESCE(ml.cnt, 0) as likes,
    sum(COALESCE(mv.cnt, 0)) OVER (ORDER BY m.month) AS running_views,
    round(
        avg(COALESCE(mv.cnt, 0)) OVER (
            ORDER BY m.month
            ROWS BETWEEN 2 PRECEDING AND CURRENT ROW
        ),
        1
    ) AS moving_avg_3m
FROM months as m
LEFT JOIN mv ON m.month = mv.month
LEFT JOIN ml ON m.month = ml.month
ORDER BY m.month;