-- Задание 04 (среднее)
-- Выведи список всех тегов (label) и посчитай, к скольким ремиксам
-- привязан каждый тег, отсортировав по популярности.
-- Ожидаемые столбцы: label, tag_count.
-- Напиши один SELECT-запрос ниже.

SELECT
    label,
    COUNT(remix_tag.tag_id) AS tag_count
FROM tags
LEFT JOIN remix_tag ON remix_tag.tag_id = tags.id
GROUP BY tags.label
ORDER BY tag_count DESC;
