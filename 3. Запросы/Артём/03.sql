-- Задание 03 (простое)
-- Выведи 10 последних добавленных ремиксов: название (title) и имя
-- исполнителя (singers.name), отсортированные по ID по убыванию.
-- Ожидаемые столбцы: title, author.
-- Напиши один SELECT-запрос ниже.

SELECT
    r.preview AS title,
    s.name AS author
FROM remixes r
JOIN singers s ON s.id = r.original_singer_id
ORDER BY r.id DESC
LIMIT 10;
