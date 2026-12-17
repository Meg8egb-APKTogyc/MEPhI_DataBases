-- Задание 09 (сложность 9/10)
-- Для каждого корневого комментария (parent_id IS NULL), у которого есть хотя
-- бы один ответ, выведи ID корня, название ремикса, общее число ответов (все
-- потомки), максимальную глубину (корень — 0, прямой ответ — 1) и число
-- различных пользователей в ветке, включая автора корня.
-- Столбцы: root_id, remix_title, replies, max_depth, participants.
-- Сортировка: replies по убыванию, root_id по возрастанию.
-- Ограничение: 10 строк.
-- Напиши один SELECT-запрос ниже.

WITH RECURSIVE branch as (
    SELECT
        c.id as root_id,
        c.id as comment_id,
        c.user_id,
        c.remix_id,
        0  as depth
    FROM comments as c
    WHERE c.parent_id IS NULL

    UNION ALL

    SELECT
        b.root_id,
        c.id,
        c.user_id,
        b.remix_id,
        b.depth + 1
    FROM branch as b
    JOIN comments as c ON c.parent_id = b.comment_id
)
SELECT
    b.root_id,
    r.title as remix_title,
    count(*) - 1 as replies,
    max(b.depth) as max_depth,
    count(DISTINCT b.user_id) as participants
FROM branch as b
JOIN remixes as r on b.remix_id = r.id
GROUP BY b.root_id, r.title
HAVING count(*) > 1
ORDER BY replies DESC, root_id
LIMIT 10