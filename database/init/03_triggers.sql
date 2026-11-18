-- =====================================================================
-- 03_triggers.sql: Триггеры обеспечения целостности данных
-- =====================================================================

-- ---------------------------------------------------------------------
-- 1. Триггер автоинкремента порядкового номера просмотра (view_order)
-- ---------------------------------------------------------------------
CREATE OR REPLACE FUNCTION fn_set_view_order()
RETURNS TRIGGER AS $$
DECLARE
    v_max_order INT;
BEGIN
    -- Если номер просмотра не был передан явно или равен дефолтному 1 при наличии других записей
    SELECT COALESCE(MAX(view_order), 0)
    INTO v_max_order
    FROM diary_entries
    WHERE user_id = NEW.user_id AND media_id = NEW.media_id;

    -- Если записи уже были, назначаем следующий номер
    IF v_max_order > 0 AND (NEW.view_order IS NULL OR NEW.view_order = 1) THEN
        NEW.view_order := v_max_order + 1;
    ELSIF NEW.view_order IS NULL THEN
        NEW.view_order := 1;
    END IF;

    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

DROP TRIGGER IF EXISTS trg_set_view_order ON diary_entries;
CREATE TRIGGER trg_set_view_order
BEFORE INSERT ON diary_entries
FOR EACH ROW
EXECUTE FUNCTION fn_set_view_order();


-- ---------------------------------------------------------------------
-- 2. Триггер проверки соответствия дат и статуса просмотра
-- ---------------------------------------------------------------------
CREATE OR REPLACE FUNCTION fn_validate_diary_entry_dates()
RETURNS TRIGGER AS $$
DECLARE
    v_planned_status_id SMALLINT;
    v_completed_status_id SMALLINT;
BEGIN
    SELECT status_id INTO v_planned_status_id FROM watch_statuses WHERE status_name = 'Запланировано';
    SELECT status_id INTO v_completed_status_id FROM watch_statuses WHERE status_name = 'Просмотрено';

    -- Для запланированного просмотра дата окончания не может быть указана
    IF NEW.status_id = v_planned_status_id AND NEW.end_date IS NOT NULL THEN
        RAISE EXCEPTION 'Запись со статусом "Запланировано" не может иметь дату завершения просмотра (end_date)'
            USING ERRCODE = 'check_violation';
    END IF;

    -- Если просмотр отмечен как "Просмотрено", но дата завершения не передана — ставим текущую
    IF NEW.status_id = v_completed_status_id AND NEW.end_date IS NULL THEN
        NEW.end_date := CURRENT_DATE;
    END IF;

    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

DROP TRIGGER IF EXISTS trg_validate_diary_entry_dates ON diary_entries;
CREATE TRIGGER trg_validate_diary_entry_dates
BEFORE INSERT OR UPDATE ON diary_entries
FOR EACH ROW
EXECUTE FUNCTION fn_validate_diary_entry_dates();


-- ---------------------------------------------------------------------
-- 3. Триггер валидации рецензий: запрет оценки контента в статусе "Запланировано"
-- ---------------------------------------------------------------------
CREATE OR REPLACE FUNCTION fn_validate_review_status()
RETURNS TRIGGER AS $$
DECLARE
    v_status_id SMALLINT;
    v_planned_status_id SMALLINT;
BEGIN
    SELECT status_id INTO v_status_id 
    FROM diary_entries 
    WHERE entry_id = NEW.entry_id;

    SELECT status_id INTO v_planned_status_id 
    FROM watch_statuses 
    WHERE status_name = 'Запланировано';

    IF v_status_id = v_planned_status_id THEN
        RAISE EXCEPTION 'Нельзя добавить оценку или рецензию для произведения со статусом "Запланировано"'
            USING ERRCODE = 'check_violation';
    END IF;

    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

DROP TRIGGER IF EXISTS trg_validate_review_status ON reviews;
CREATE TRIGGER trg_validate_review_status
BEFORE INSERT OR UPDATE ON reviews
FOR EACH ROW
EXECUTE FUNCTION fn_validate_review_status();


-- ---------------------------------------------------------------------
-- 4. Триггер обновления метки updated_at при редактировании отзыва
-- ---------------------------------------------------------------------
CREATE OR REPLACE FUNCTION fn_update_review_timestamp()
RETURNS TRIGGER AS $$
BEGIN
    NEW.updated_at := CURRENT_TIMESTAMP;
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

DROP TRIGGER IF EXISTS trg_update_review_timestamp ON reviews;
CREATE TRIGGER trg_update_review_timestamp
BEFORE UPDATE ON reviews
FOR EACH ROW
EXECUTE FUNCTION fn_update_review_timestamp();