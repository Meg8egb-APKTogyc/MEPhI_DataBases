-- Задание 09 (сложное)
-- Выведи просмотры ремиксов за 2025 год (с 2025-01-01 по 2025-12-31):
-- название ремикса (preview), имя пользователя, дату просмотра в формате
-- YYYY-MM-DD и номер просмотра внутри месяца (от более поздних к более ранним).
-- Ожидаемые столбцы: title, user_name, view_date, rn_in_month.
-- Сортировка: view_date по убыванию, title по возрастанию.
-- Ограничение: 10 строк.
-- Напиши один SELECT-запрос ниже.

SELECT
    remixes.title as title,
    users.name as user_name,
    to_char(views.viewed_at, 'YYYY-MM-DD') as view_date,
    row_number() OVER (
        PARTITION BY date_trunc('month', views.viewed_at)
        ORDER BY views.viewed_at DESC
    ) as rn_in_month
FROM views
JOIN remixes ON remixes.id = views.remix_id
JOIN users ON users.id = views.user_id
WHERE views.viewed_at >= '2025-01-01'
  AND views.viewed_at < '2026-01-01'
ORDER BY view_date DESC, title
LIMIT 10;