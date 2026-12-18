-- Задание 05 (среднее)
-- Найди ремиксеров, у которых есть хотя бы один ремикс с подстрокой 'remix'
-- в названии (remixes.title, без учёта регистра), который никогда не попадал
-- в таблицу chart.
-- Выведи имя ремиксера, количество таких ремиксов и суммарное число лайков
-- на эти ремиксы (если лайков нет — 0).
-- Ожидаемые столбцы: name, remixes_count, likes_count.
-- Сортировка: likes_count по убыванию, remixes_count по убыванию,
-- name по возрастанию.
-- Ограничение: 10 строк.
-- Напиши один SELECT-запрос ниже.

SELECT
    remixers.name as name,
    count(DISTINCT remixes.id) as remixes_count,
    count(likes.id) as likes_count
FROM remixers
JOIN remixes ON remixers.id = remixes.remixer_id
LEFT JOIN likes ON remixes.id = likes.remix_id
WHERE lower(remixes.title) LIKE '%remix%'
  AND NOT EXISTS (
      SELECT 1
      FROM chart
      WHERE chart.remix_id = remixes.id
  )
GROUP BY remixers.id, remixers.name
ORDER BY likes_count DESC, remixes_count DESC, name
LIMIT 10;

