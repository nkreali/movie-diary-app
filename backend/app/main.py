from fastapi import FastAPI, Depends, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import RedirectResponse
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession
from app.database import get_db

from app.api.v1.auth import router as auth_router
from app.api.v1.tmdb import router as tmdb_router
from app.api.v1.diary import router as diary_router
from app.api.v1.reviews import router as reviews_router
from app.api.v1.analytics import router as analytics_router

app = FastAPI(
    title="Personal Movie Diary API",
    version="1.0.0",
    description="REST API для информационной системы ведения персонального дневника кинофильмов и сериалов"
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Подключение всех веток API
app.include_router(auth_router, prefix="/api/v1")
app.include_router(tmdb_router, prefix="/api/v1")
app.include_router(diary_router, prefix="/api/v1")
app.include_router(reviews_router, prefix="/api/v1")
app.include_router(analytics_router, prefix="/api/v1")


@app.get("/", include_in_schema=False)
async def root():
    return RedirectResponse(url=app.url_path_for("health_check"))


@app.get("/api/health", tags=["System"])
async def health_check(db: AsyncSession = Depends(get_db)):
    """Проверка доступности сервиса и связи с PostgreSQL в Docker."""
    try:
        result = await db.execute(text("SELECT 1;"))
        scalar_val = result.scalar()
        return {
            "status": "healthy",
            "database": "connected" if scalar_val == 1 else "unexpected_result"
        }
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Ошибка соединения с БД: {str(e)}"
        )
