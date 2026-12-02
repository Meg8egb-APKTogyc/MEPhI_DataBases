-- ==============================================================================
-- Zemlyanika
-- ==============================================================================

-- 🟢 ПРОСТЫЕ (3)
-- 1. Выведи названия (title) и годы выпуска (year) всех альбомов, отсортированные от новых к старым.
SELECT
    title,
    year
FROM albums
ORDER BY year DESC;
-- 2. Найди всех пользователей (users), у которых роль (role) — 'admin', и выведи их имена (name).
SELECT
    name
FROM users WHERE role = 'admin';
-- 3. Выведи 10 последних добавленных ремиксов: название (title) и имя автора (new_author), отсортированные по ID по убыванию.
SELECT
    title,
    new_author
FROM remixes
ORDER BY id DESC
LIMIT 10;
-- 🟡 СРЕДНИЕ (4)
-- 4. Выведи список всех тегов (label) и посчитай, к скольким ремиксам привязан каждый тег, отсортировав по популярности.
SELECT
    label,
    COUNT(remix_tag.tag_id) as tag_count
FROM tags
LEFT JOIN remix_tag ON remix_tag.tag_id = tags.id
GROUP BY tags.label
ORDER BY tag_count DESC;
-- 5. Выведи названия всех публичных плейлистов, а также имя пользователя, который их создал.
SELECT
    playlists.title as title,
    name
FROM playlists
JOIN users ON playlists.user_id = users.id
WHERE is_public = true;
-- 6. Найди все комментарии к конкретному ремиксу,
---  выведи текст комментария, дату его создания и имя пользователя, который его оставил.
SELECT
    text,
    created_at,
    users.name as name
FROM comments 
JOIN users ON users.id = comments.user_id
WHERE comments.remix_id = 4;
-- 7. Выведи топ-5 ремиксов из таблицы chart: название ремикса, его место (place) и количество просмотров (views).
SELECT
    remixes.title as title,
    chart.place as place,
    chart.views as viewes
FROM chart
JOIN remixes ON chart.remix_id = remixes.id
ORDER BY place
LIMIT 5;
-- 🔴 СЛОЖНЫЕ (3)
-- 8. Выведи список ремиксеров (remixers) и укажи, на какого исполнителя (singers.name) они подписаны как на любимого 
-- (favorite_singer_id), при этом исключи тех, у кого любимый исполнитель не указан.
SELECT 
    remixers.name as remixer_name,
    singers.name as singer_name
FROM remixers
JOIN singers ON remixers.favorite_singer_id = singers.id;
-- 9. Для каждого ремикса выведи его название, а также количество лайков и количество просмотров,
--   которые он собрал.
SELECT
    remixes.title as title,
    (SELECT COUNT (*) FROM likes WHERE likes.remix_id = remixes.id) as likes_count,
    (SELECT COUNT (*) FROM views WHERE views.remix_id = remixes.id) as views_count
FROM remixes;
-- 10. Найди пользователей, которые оставили более 5 комментариев, и выведи их имена и общее количество написанных ими комментариев.
SELECT
    users.name,
    COUNT(*) as comments_count
FROM users
JOIN comments ON comments.user_id = users.id
GROUP BY users.name, users.id
HAVING count(*) > 5;


-- ==============================================================================
-- Meg8egb
-- ==============================================================================

-- 🟢 ПРОСТЫЕ (3)
-- 11. Выведи имена всех исполнителей (singers), чей возраст (age) больше 30 лет, и их музыкальный жанр (genre).
-- 12. Выведи названия (label) всех тегов, которые были созданы после 1 января 2024 года.
-- 13. Найди все ремиксы, у которых отсутствует ссылка на источник (source_url IS NULL).

-- 🟡 СРЕДНИЕ (4)
-- 14. Выведи средний возраст (AVG) всех ремиксеров (remixers), округленный до целого числа.
-- 15. Выведи список плейлистов, в которых больше 5 ремиксов (используй playlist_remix), укажи название плейлиста и количество треков в нём.
-- 16. Найди все комментарии, которые являются ответами на другие комментарии (у которых parent_id не пустой). Выведи текст ответа и ID родительского комментария.
-- 17. Выведи имена пользователей и количество плейлистов, которые они создали, но только для тех пользователей, у кого есть хотя бы один плейлист.

-- 🔴 СЛОЖНЫЕ (3)
-- 18. Найди самого популярного исполнителя (оригинального, original_singer_id): выведи его имя и посчитай, на какое суммарное количество просмотров (views) были собраны ремиксы, где он является оригинальным исполнителем.
-- 19. Выведи названия ремиксов, которые ни разу не лайкнули (используй LEFT JOIN с таблицей likes и проверку на NULL или NOT EXISTS).
-- 20. Найди пользователей, которые ставили лайки на ремиксы, но при этом никогда не оставляли комментариев к этим же ремиксам (сложное условие с EXCEPT или NOT IN).

