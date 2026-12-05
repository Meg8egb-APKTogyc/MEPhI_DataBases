-- Задание 03 (сложность 3/10)
-- Для каждого тега, к которому привязано хотя бы 10 ремиксов, выведи метку,
-- количество ремиксов и среднее число просмотров на один ремикс, округлённое
-- до одного знака после запятой. Ремиксы без просмотров считаются как 0.
-- Столбцы: label, remixes, avg_views.
-- Сортировка: avg_views по убыванию, label по возрастанию.
-- Ограничение: 10 строк.
-- Напиши один SELECT-запрос ниже.

SELECT
    tags.label as label,
    count(DISTINCT remix_tag.remix_id) as remixes,
    round(COALESCE(sum(v.views), 0)::numeric
              / count(DISTINCT remix_tag.remix_id), 1) as avg_views
FROM tags
LEFT JOIN remix_tag ON tags.id = remix_tag.tag_id
LEFT JOIN (
    SELECT
        remix_id,
        count(*) as views
    FROM views
    GROUP BY remix_id
) v ON remix_tag.remix_id = v.remix_id
GROUP BY label
HAVING count(DISTINCT remix_tag.remix_id) >= 10
ORDER BY avg_views DESC, label
LIMIT 10;

