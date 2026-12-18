-- Задание 02 (простое)
-- Посчитай общее количество ремиксеров,
-- у которых не указан любимый исполнитель.
-- Ожидаемый столбец: cnt.
-- Напиши один SELECT-запрос ниже.

SELECT
    count(*) as cnt
FROM remixers
WHERE favorite_singer_id IS NULL