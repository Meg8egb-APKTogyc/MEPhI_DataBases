-- Задание 01 (простое)
-- Выведи названия (title) и годы выпуска (year) всех альбомов,
-- отсортированные от новых к старым.
-- Ожидаемые столбцы: title, year.
-- Напиши один SELECT-запрос ниже.

SELECT
    title,
    year
FROM albums
ORDER BY year DESC;
