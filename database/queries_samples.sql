-- =====================================================================
-- queries_samples.sql: Параметрические запросы к базе данных
-- Проект: Персональный дневник просмотра кинофильмов и сериалов
-- =====================================================================

-- ---------------------------------------------------------------------
-- Запрос 1: Выборка записей дневника пользователя с фильтрацией по статусу
-- Назначение: Заполнение главного экрана «Мой дневник» в PyQt6
-- Параметры:
--   $1 - ID пользователя (INT)
--   $2 - ID статуса просмотра (SMALLINT, опционально, NULL для всех статусов)
-- ---------------------------------------------------------------------
PREPARE get_user_diary_entries(INT, SMALLINT) AS
SELECT 
    de.entry_id,
    de.view_order,
    de.start_date,
    de.end_date,
    ws.status_id,
    ws.status_name,
    m.media_id,
    m.tmdb_id,
    m.title,
    m.original_title,
    m.release_date,
    m.duration_minutes,
    m.poster_path,
    mt.type_name AS media_type,
    r.review_id,
    r.rating,
    r.review_text,
    r.updated_at AS review_updated_at
FROM diary_entries de
JOIN media m ON de.media_id = m.media_id
JOIN media_types mt ON m.media_type_id = mt.media_type_id
JOIN watch_statuses ws ON de.status_id = ws.status_id
LEFT JOIN reviews r ON de.entry_id = r.entry_id
WHERE de.user_id = $1
  AND ($2 IS NULL OR de.status_id = $2)
ORDER BY COALESCE(de.end_date, de.start_date, de.created_at::date) DESC, de.view_order DESC;


-- ---------------------------------------------------------------------
-- Запрос 2: Поиск фильма или сериала в локальном кэше по названию
-- Назначение: Быстрая проверка наличия медиаобъекта в БД перед запросом к TMDB
-- Параметры:
--   $1 - Шаблон поисковой строки (TEXT, например '%Матрица%')
--   $2 - ID типа медиаконтента (SMALLINT, опционально)
-- ---------------------------------------------------------------------
PREPARE search_cached_media(TEXT, SMALLINT) AS
SELECT 
    m.media_id,
    m.tmdb_id,
    m.title,
    m.original_title,
    m.release_date,
    m.duration_minutes,
    m.poster_path,
    mt.type_name,
    COALESCE(STRING_AGG(g.genre_name, ', '), '') AS genres_list
FROM media m
JOIN media_types mt ON m.media_type_id = mt.media_type_id
LEFT JOIN media_genres mg ON m.media_id = mg.media_id
LEFT JOIN genres g ON mg.genre_id = g.genre_id
WHERE (m.title ILIKE $1 OR m.original_title ILIKE $1)
  AND ($2 IS NULL OR m.media_type_id = $2)
GROUP BY m.media_id, mt.type_name
ORDER BY m.release_date DESC NULLS LAST;


-- ---------------------------------------------------------------------
-- Запрос 3: История всех сеансов конкретного произведения пользователем
-- Назначение: Отображение карточки повторных просмотров (Rewatch history)
-- Параметры:
--   $1 - ID пользователя (INT)
--   $2 - ID медиаобъекта (INT)
-- ---------------------------------------------------------------------
PREPARE get_media_watch_history(INT, INT) AS
SELECT 
    de.entry_id,
    de.view_order,
    ws.status_name,
    de.start_date,
    de.end_date,
    r.rating,
    r.review_text,
    r.created_at AS review_created_at
FROM diary_entries de
JOIN watch_statuses ws ON de.status_id = ws.status_id
LEFT JOIN reviews r ON de.entry_id = r.entry_id
WHERE de.user_id = $1 
  AND de.media_id = $2
ORDER BY de.view_order ASC;


-- ---------------------------------------------------------------------
-- Запрос 4: Распределение личных оценок пользователя (Гистограмма)
-- Назначение: Построение аналитического графика в PyQt6
-- Параметры:
--   $1 - ID пользователя (INT)
-- ---------------------------------------------------------------------
PREPARE get_user_rating_distribution(INT) AS
SELECT 
    r.rating,
    COUNT(r.review_id)::BIGINT AS rating_count
FROM reviews r
JOIN diary_entries de ON r.entry_id = de.entry_id
WHERE de.user_id = $1 
  AND r.rating IS NOT NULL
GROUP BY r.rating
ORDER BY r.rating ASC;


-- ---------------------------------------------------------------------
-- Запрос 5: Параметрический вызов аналитической функции топа жанров
-- Назначение: Получение любимых жанров за заданный интервал дат
-- Параметры:
--   $1 - ID пользователя (INT)
--   $2 - Начальная дата (DATE)
--   $3 - Конечная дата (DATE)
--   $4 - Лимит строк (INT)
-- ---------------------------------------------------------------------
PREPARE call_top_genres(INT, DATE, DATE, INT) AS
SELECT * FROM get_top_genres_for_user($1, $2, $3, $4);


-- ---------------------------------------------------------------------
-- Запрос 6: Параметрический вызов сводной статистики пользователя
-- Назначение: Заполнение плашек KPI (количество, хронометраж, средний балл)
-- Параметры:
--   $1 - ID пользователя (INT)
--   $2 - Начальная дата (DATE)
--   $3 - Конечная дата (DATE)
-- ---------------------------------------------------------------------
PREPARE call_summary_stats(INT, DATE, DATE) AS
SELECT * FROM get_user_summary_stats($1, $2, $3);


-- ---------------------------------------------------------------------
-- Запрос 7: Параметрическое добавление нового сеанса просмотра
-- Назначение: Создание записи сеанса (триггер сам определит view_order)
-- Параметры:
--   $1 - ID пользователя (INT)
--   $2 - ID медиаобъекта (INT)
--   $3 - ID статуса просмотра (SMALLINT)
--   $4 - Дата начала (DATE)
--   $5 - Дата завершения (DATE)
-- ---------------------------------------------------------------------
PREPARE insert_diary_entry(INT, INT, SMALLINT, DATE, DATE) AS
INSERT INTO diary_entries (user_id, media_id, status_id, start_date, end_date)
VALUES ($1, $2, $3, $4, $5)
RETURNING entry_id, view_order, created_at;

-- ---------------------------------------------------------------------
-- Справка: Вызов хранимой процедуры в приложении
-- В PostgreSQL команда CALL не оборачивается в PREPARE, а вызывается
-- напрямую через биндинг драйвера (asyncpg/psycopg):
-- CALL sp_add_diary_entry(:user_id, :media_id, :status_id, :start_date, :end_date, :rating, :review_text, NULL);
-- ---------------------------------------------------------------------