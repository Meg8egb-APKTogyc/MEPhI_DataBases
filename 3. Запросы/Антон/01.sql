-- Задание 01 (сложность 1/10)
-- Для каждого жанра (singers.genre), в котором хотя бы 5 исполнителей,
-- выведи жанр, число исполнителей и средний возраст, округлённый до одного
-- знака после запятой. Жанры NULL не учитывай.
-- Столбцы: genre, singers, avg_age.
-- Сортировка: singers по убыванию, затем genre по возрастанию.
-- Ожидается строк: 8.
-- Напиши один SELECT-запрос ниже.

SELECT
    genre,
    count(*) as singers,
    round(avg(age), 1) as avg_age
FROM  singers
WHERE genre IS NOT NULL
GROUP BY genre
HAVING count(*) >= 5;