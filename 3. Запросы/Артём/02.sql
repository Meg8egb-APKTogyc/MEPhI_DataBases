-- Задание 02 (простое)
-- Найди всех пользователей (users), у которых роль (role) — 'admin',
-- и выведи их имена (name).
-- Ожидаемый столбец: name.
-- Напиши один SELECT-запрос ниже.

SELECT
    name
FROM users
WHERE role = 'admin';
