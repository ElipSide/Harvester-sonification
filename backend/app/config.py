"""Конфигурация приложения из переменных окружения."""
import os


def _split_csv(value: str) -> list[str]:
    return [item.strip() for item in (value or "").split(",") if item.strip()]


# Строка подключения к боевой PostgreSQL (та же БД, что у проекта harvester_news).
PG_CONNINFO: str = os.getenv(
    "PG_CONNINFO",
    "dbname=serp_robot user=postgres password=postgres host=localhost port=5432",
)

# Схема, где лежат таблицы событий и тем (events, topic_daily_stats).
EVENTS_SCHEMA: str = os.getenv("EVENTS_SCHEMA", "harvester_news")

# Префикс API. Фронт обращается к /api/*, nginx проксирует на backend.
API_PREFIX: str = os.getenv("API_PREFIX", "/api")

# Разрешённые origin'ы для CORS (на случай прямого обращения к API в обход nginx).
CORS_ORIGINS: list[str] = _split_csv(
    os.getenv("CORS_ORIGINS", "http://localhost:8080,http://127.0.0.1:8080")
) or ["*"]

# Размер пула подключений.
DB_POOL_MIN: int = int(os.getenv("DB_POOL_MIN", "1"))
DB_POOL_MAX: int = int(os.getenv("DB_POOL_MAX", "5"))
