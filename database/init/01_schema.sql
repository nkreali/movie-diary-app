-- 01_schema.sql: Схема базы данных (3NF)
-- Проект: Персональный дневник просмотра кинофильмов и сериалов

-- 1. Справочник категорий медиаконтента (Фильм / Сериал)
CREATE TABLE IF NOT EXISTS media_types (
    media_type_id SMALLSERIAL PRIMARY KEY,
    type_name VARCHAR(20) NOT NULL UNIQUE
);

-- 2. Справочник статусов просмотра
CREATE TABLE IF NOT EXISTS watch_statuses (
    status_id SMALLSERIAL PRIMARY KEY,
    status_name VARCHAR(30) NOT NULL UNIQUE
);

-- 3. Учетные записи пользователей
CREATE TABLE IF NOT EXISTS users (
    user_id SERIAL PRIMARY KEY,
    username VARCHAR(50) NOT NULL UNIQUE,
    email VARCHAR(255) NOT NULL UNIQUE,
    password_hash VARCHAR(255) NOT NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP
);

-- 4. Справочник жанров (сопоставление с классификацией TMDB)
CREATE TABLE IF NOT EXISTS genres (
    genre_id SERIAL PRIMARY KEY,
    tmdb_genre_id INT NOT NULL UNIQUE,
    genre_name VARCHAR(50) NOT NULL UNIQUE
);

-- 5. Локальный кэш медиаконтента из TMDB
CREATE TABLE IF NOT EXISTS media (
    media_id SERIAL PRIMARY KEY,
    tmdb_id INT NOT NULL,
    media_type_id SMALLINT NOT NULL REFERENCES media_types(media_type_id) ON DELETE RESTRICT,
    title VARCHAR(255) NOT NULL,
    original_title VARCHAR(255),
    release_date DATE,
    duration_minutes INT CHECK (duration_minutes > 0),
    overview TEXT,
    poster_path VARCHAR(255),
    created_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT uq_media_tmdb_type UNIQUE (tmdb_id, media_type_id)
);

-- 6. Связь медиаконтента и жанров (отношение M:N)
CREATE TABLE IF NOT EXISTS media_genres (
    media_id INT NOT NULL REFERENCES media(media_id) ON DELETE CASCADE,
    genre_id INT NOT NULL REFERENCES genres(genre_id) ON DELETE RESTRICT,
    PRIMARY KEY (media_id, genre_id)
);

-- 7. Записи дневника просмотров с поддержкой повторных сеансов
CREATE TABLE IF NOT EXISTS diary_entries (
    entry_id BIGSERIAL PRIMARY KEY,
    user_id INT NOT NULL REFERENCES users(user_id) ON DELETE CASCADE,
    media_id INT NOT NULL REFERENCES media(media_id) ON DELETE RESTRICT,
    status_id SMALLINT NOT NULL REFERENCES watch_statuses(status_id) ON DELETE RESTRICT,
    view_order INT NOT NULL DEFAULT 1 CHECK (view_order > 0),
    start_date DATE,
    end_date DATE,
    created_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT uq_user_media_view UNIQUE (user_id, media_id, view_order),
    CONSTRAINT chk_dates_order CHECK (end_date IS NULL OR start_date IS NULL OR end_date >= start_date)
);

-- 8. Рецензии и личные оценки (связь 1:1 к сеансу просмотра)
CREATE TABLE IF NOT EXISTS reviews (
    review_id BIGSERIAL PRIMARY KEY,
    entry_id BIGINT NOT NULL UNIQUE REFERENCES diary_entries(entry_id) ON DELETE CASCADE,
    rating SMALLINT CHECK (rating BETWEEN 1 AND 10),
    review_text TEXT,
    created_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMPTZ
);

-- =====================================================================
-- Индексы для оптимизации выборок и аналитических запросов
-- =====================================================================
CREATE INDEX IF NOT EXISTS idx_diary_entries_user_id ON diary_entries(user_id);
CREATE INDEX IF NOT EXISTS idx_diary_entries_media_id ON diary_entries(media_id);
CREATE INDEX IF NOT EXISTS idx_diary_entries_dates ON diary_entries(start_date, end_date);
CREATE INDEX IF NOT EXISTS idx_reviews_rating ON reviews(rating);