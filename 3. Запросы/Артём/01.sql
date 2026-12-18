-- Задание 01 (простое)
-- Выведи имя (name) и возраст (age) самого младшего исполнителя,
-- у которого указаны жанр и возраст .
-- При равенстве возраста выбери исполнителя с меньшим id.
-- Ожидаемые столбцы: name, age.
-- Напиши один SELECT-запрос ниже.
SELECT
    name,
    age
FROM singers
WHERE genre IS NOT NULL AND age IS NOT NULL
ORDER BY age, id
LIMIT 1