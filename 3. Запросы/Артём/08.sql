-- Задание 08 (сложное)
-- Выведи список ремиксеров (remixers) и укажи, на какого исполнителя
-- (singers.name) они подписаны как на любимого (favorite_singer_id),
-- при этом исключи тех, у кого любимый исполнитель не указан.
-- Ожидаемые столбцы: remixer_name, singer_name.
-- Напиши один SELECT-запрос ниже.

SELECT
    remixers.name AS remixer_name,
    singers.name AS singer_name
FROM remixers
JOIN singers ON remixers.favorite_singer_id = singers.id;
