# 🎬 Movie Diary

### Информационная система для ведения дневника просмотров кинофильмов и сериалов

Приложение для организации персональной коллекции просмотренных фильмов и сериалов, ведения дневника просмотров и анализа пользовательских предпочтений.

Система использует **TMDB API** в качестве источника информации о фильмах и сериалах, а также предоставляет собственную базу данных для хранения пользовательских данных, истории просмотров и оценок.

---

## 🛠 Технологический стек

|Компонент|Технологии|
|---|---|
|Backend|Python, FastAPI|
|Frontend|Python, PyQt6|
|База данных|PostgreSQL|
|Контейнеризация|Docker, Docker Compose|
|Внешний API|TMDB API|
|Аутентификация|JWT|

---

## ✨ Основные возможности

- 🎞 **Дневник просмотров** — ведение персональной истории просмотра фильмов и сериалов.
- ⭐ **Оценки** — возможность сохранять пользовательские оценки просмотренного контента.
- 📺 **Статусы просмотра** — организация записей по статусам просмотра.
- 🔎 **Интеграция с TMDB** — получение информации о фильмах и сериалах через внешний API.
- 👤 **Пользовательская система** — хранение учётных записей и персональных данных пользователей.
- 📊 **Аналитика** — получение статистики просмотров и анализ предпочтений, включая популярные жанры.
- 🔐 **Безопасность** — аутентификация пользователей с использованием JWT.

---

## 🏗 Архитектура системы

Приложение построено по клиент-серверной архитектуре.

**Взаимодействие компонентов:**

1. Пользователь работает с десктопным приложением на PyQt6.
2. Клиент отправляет HTTP-запросы к серверной части на FastAPI.
3. Backend обрабатывает запросы, взаимодействует с PostgreSQL и выполняет необходимые операции с данными.
4. Для получения информации о кино- и телепроектах используется TMDB API.

---

## 🚀 Запуск проекта

### Требования

Перед запуском необходимо установить:

- Python 3.10+
- Docker и Docker Compose
- Git
- API-ключ TMDB

### 1. Клонирование репозитория

```
git clone <REPOSITORY_URL>
cd movie-diary-app
```

### 2. Настройка переменных окружения

Рабочий файл — `../.env`, на уровень выше корня репозитория. Если он уже есть, пропустите копирование. Команды ниже выполняются из `movie-diary-app`; в самом репозитории хранится только `.env.example`.

**Windows (PowerShell):**
```
if (-not (Test-Path ../.env)) { Copy-Item .env.example ../.env }
```

**Linux:**
```
test -e ../.env || cp .env.example ../.env
```

Заполните необходимые параметры в `../.env`:

```
# PostgreSQL
POSTGRES_USER=diary_admin
POSTGRES_PASSWORD=your_secure_password
POSTGRES_DB=movie_diary
POSTGRES_HOST=localhost
POSTGRES_PORT=5433

# TMDB API
TMDB_API_KEY=your_tmdb_api_key_v3_here

# FastAPI / JWT
SECRET_KEY=your_secret_key
ALGORITHM=HS256
ACCESS_TOKEN_EXPIRE_MINUTES=1440
```

Получить API-ключ TMDB можно в [личном кабинете The Movie Database](https://www.themoviedb.org/settings/api).

> ⚠️ Файл `.env` содержит конфиденциальные данные и не должен попадать в публичный репозиторий.

### 3. Создание виртуального окружения

**Windows (PowerShell):**
```
python -m venv .venv

Set-ExecutionPolicy -Scope Process -ExecutionPolicy RemoteSigned
.\.venv\Scripts\Activate.ps1
```

**Linux (Bash):**
```
python3 -m venv .venv
source .venv/bin/activate
```

В активированном окружении установите зависимости сервера и клиента из корня проекта:
```
python -m pip install -r backend/requirements.txt -r frontend/requirements.txt
```

### 4. Запуск базы данных PostgreSQL

Из корневой директории проекта выполните:
```
docker compose --env-file ../.env up -d postgres_db
```

Compose подставляет из `../.env` параметры подключения и внешний порт, а контейнеру передаёт только переменные PostgreSQL. На чистом клоне без файла окружения `docker compose up -d postgres_db` запустит БД с локальными значениями по умолчанию (порт `5432`). Для поиска в TMDB нужен ключ.

Проверить состояние контейнера:
```
docker compose --env-file ../.env ps
```

Контейнер `postgres_db` должен находиться в состоянии `Up` (или `healthy`).

### 5. Запуск Backend (FastAPI)

Откройте первый терминал.

Если виртуальное окружение ещё не активировано, активируйте его.

**Windows (PowerShell):**
```
cd backend
uvicorn app.main:app --reload --port 8000
```

**Linux (Bash):**
```
cd backend
uvicorn app.main:app --reload --port 8000
```

После успешного запуска API будет доступен по адресам:
- Проверка API и подключения к БД: [http://127.0.0.1:8000/api/health](http://127.0.0.1:8000/api/health)
- Swagger UI: [http://127.0.0.1:8000/docs](http://127.0.0.1:8000/docs)

### 6. Запуск Desktop Client (PyQt6)

Откройте второй терминал.

Активируйте виртуальное окружение и перейдите в директорию `frontend`.

**Windows (PowerShell):**
```
cd frontend
python run.py
```

**Linux (Bash):**
```
source .venv/bin/activate
cd frontend
python3 run.py
```

> Примечание: в Linux перед запуском необходимо находиться в корневой директории проекта при активации виртуального окружения. Для работы PyQt6 также требуется графическая среда.

После выполнения всех шагов десктопное приложение будет готово к работе.

### 7. Остановка приложения

1. Закройте окно десктопного приложения.
2. В терминале Backend нажмите `Ctrl + C`.
3. Остановите контейнер PostgreSQL:
```
docker compose stop
```

---

---

## 🗄 Работа с базой данных

В качестве основной СУБД используется PostgreSQL.

Данные хранятся в Docker Volume, что позволяет сохранять содержимое базы данных при остановке и пересоздании контейнеров без удаления тома.

Скрипты `database/init` выполняются автоматически только при первом запуске с пустым томом. Чтобы применить обновлённые триггеры к существующей БД, выполните из корня проекта:
```
docker compose exec -T postgres_db sh -c 'psql -v ON_ERROR_STOP=1 --single-transaction -U "$POSTGRES_USER" -d "$POSTGRES_DB" -f /docker-entrypoint-initdb.d/03_triggers.sql'
```

Для подключения к PostgreSQL:
```
docker compose exec -it postgres_db psql -U diary_admin -d movie_diary
```

Для выхода из консоли:
```
\q
```

### Резервное копирование

Создание SQL-дампа:
```
docker compose exec -T postgres_db pg_dump -U diary_admin -d movie_diary > backup.sql
```

Восстановление из дампа:
```
Get-Content backup.sql | docker compose exec -T postgres_db psql -U diary_admin -d movie_diary
```

> ⚠️ **Внимание!** Команда `docker compose down -v` удаляет Docker Volumes, включая том с данными PostgreSQL. Не используйте её, если не планируете полностью удалить базу данных. 

---

## 🎬 Источник данных

Информация о фильмах и сериалах предоставляется сервисом [The Movie Database (TMDB)](https://www.themoviedb.org/).

This product uses the TMDB API but is not endorsed or certified by TMDB.

---
## 👨‍💻 Автор

Проект разработан в рамках учебного / индивидуального проекта.

**Movie Diary** — система для удобного ведения персонального дневника просмотров кинофильмов и сериалов.