-- =====================================================================
-- 04_procedures.sql: Хранимые функции и процедуры
-- =====================================================================

-- ---------------------------------------------------------------------
-- 1. Функция получения суммарной аналитики пользователя за период
-- ---------------------------------------------------------------------
CREATE OR REPLACE FUNCTION get_user_summary_stats(
    p_user_id INT,
    p_from_date DATE DEFAULT NULL,
    p_to_date DATE DEFAULT NULL
)
RETURNS TABLE (
    total_entries BIGINT,
    completed_movies BIGINT,
    completed_tv_shows BIGINT,
    total_duration_minutes BIGINT,
    average_rating NUMERIC(4, 2)
) AS $$
DECLARE
    v_completed_status_id SMALLINT;
BEGIN
    SELECT status_id INTO v_completed_status_id 
    FROM watch_statuses 
    WHERE status_name = 'Просмотрено';

    RETURN QUERY
    WITH filtered_entries AS (
        SELECT 
            de.entry_id,
            de.media_id,
            de.status_id,
            de.end_date,
            m.duration_minutes,
            mt.type_name,
            r.rating
        FROM diary_entries de
        JOIN media m ON de.media_id = m.media_id
        JOIN media_types mt ON m.media_type_id = mt.media_type_id
        LEFT JOIN reviews r ON de.entry_id = r.entry_id
        WHERE de.user_id = p_user_id
          AND (p_from_date IS NULL OR de.end_date >= p_from_date)
          AND (p_to_date IS NULL OR de.end_date <= p_to_date)
    )
    SELECT
        COUNT(*)::BIGINT AS total_entries,
        COUNT(*) FILTER (WHERE fe.status_id = v_completed_status_id AND fe.type_name = 'Фильм')::BIGINT AS completed_movies,
        COUNT(*) FILTER (WHERE fe.status_id = v_completed_status_id AND fe.type_name = 'Сериал')::BIGINT AS completed_tv_shows,
        COALESCE(SUM(fe.duration_minutes) FILTER (WHERE fe.status_id = v_completed_status_id), 0)::BIGINT AS total_duration_minutes,
        ROUND(AVG(fe.rating)::NUMERIC, 2) AS average_rating
    FROM filtered_entries fe;
END;
$$ LANGUAGE plpgsql;


-- ---------------------------------------------------------------------
-- 2. Функция получения топа жанров пользователя за период
-- ---------------------------------------------------------------------
CREATE OR REPLACE FUNCTION get_top_genres_for_user(
    p_user_id INT,
    p_from_date DATE DEFAULT NULL,
    p_to_date DATE DEFAULT NULL,
    p_limit INT DEFAULT 5
)
RETURNS TABLE (
    genre_id INT,
    genre_name VARCHAR,
    view_count BIGINT,
    average_rating NUMERIC(4, 2)
) AS $$
DECLARE
    v_completed_status_id SMALLINT;
BEGIN
    SELECT status_id INTO v_completed_status_id 
    FROM watch_statuses 
    WHERE status_name = 'Просмотрено';

    RETURN QUERY
    SELECT 
        g.genre_id,
        g.genre_name,
        COUNT(DISTINCT de.entry_id)::BIGINT AS view_count,
        ROUND(AVG(r.rating)::NUMERIC, 2) AS average_rating
    FROM diary_entries de
    JOIN media m ON de.media_id = m.media_id
    JOIN media_genres mg ON m.media_id = mg.media_id
    JOIN genres g ON mg.genre_id = g.genre_id
    LEFT JOIN reviews r ON de.entry_id = r.entry_id
    WHERE de.user_id = p_user_id
      AND de.status_id = v_completed_status_id
      AND (p_from_date IS NULL OR de.end_date >= p_from_date)
      AND (p_to_date IS NULL OR de.end_date <= p_to_date)
    GROUP BY g.genre_id, g.genre_name
    ORDER BY view_count DESC, average_rating DESC NULLS LAST
    LIMIT p_limit;
END;
$$ LANGUAGE plpgsql;


-- ---------------------------------------------------------------------
-- 3. Хранимая процедура добавления сеанса просмотра с опциональной рецензией
-- ---------------------------------------------------------------------
CREATE OR REPLACE PROCEDURE sp_add_diary_entry(
    IN p_user_id INT,
    IN p_media_id INT,
    IN p_status_id SMALLINT,
    IN p_start_date DATE,
    IN p_end_date DATE,
    IN p_rating SMALLINT,
    IN p_review_text TEXT,
    INOUT p_entry_id BIGINT DEFAULT NULL
) AS $$
BEGIN
    -- Вставка записи сеанса (триггер сам вычислит view_order и провалидирует даты)
    INSERT INTO diary_entries (
        user_id,
        media_id,
        status_id,
        start_date,
        end_date
    ) VALUES (
        p_user_id,
        p_media_id,
        p_status_id,
        p_start_date,
        p_end_date
    )
    RETURNING entry_id INTO p_entry_id;

    -- Если передана оценка или текст рецензии — создаем отзыв
    IF p_rating IS NOT NULL OR (p_review_text IS NOT NULL AND BTRIM(p_review_text) <> '') THEN
        INSERT INTO reviews (
            entry_id,
            rating,
            review_text
        ) VALUES (
            p_entry_id,
            p_rating,
            p_review_text
        );
    END IF;
END;
$$ LANGUAGE plpgsql;