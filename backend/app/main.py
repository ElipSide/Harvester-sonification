"""FastAPI backend — отдаёт боевые данные БД как CSV в формате демо-выгрузок.

Фронт (harvester_sonification) обращается к /api/*.csv и прогоняет их через свой
штатный парсер. Так мы получаем «такой же фронт и полный функционал», но на
реальном подключении к БД вместо ручной загрузки файлов.
"""
import csv
import io
import json
from datetime import date, datetime
from decimal import Decimal

from fastapi import APIRouter, FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse, Response

from . import config, db, queries

app = FastAPI(title="Harvester Sonification API", version="1.0.0")
app.add_middleware(
    CORSMiddleware,
    allow_origins=config.CORS_ORIGINS,
    allow_methods=["GET"],
    allow_headers=["*"],
)

api = APIRouter(prefix=config.API_PREFIX)


# ── сериализация значений ────────────────────────────────────────────────────
def _scalar(value) -> str:
    if value is None:
        return ""
    if isinstance(value, bool):
        return "true" if value else "false"
    if isinstance(value, Decimal):
        return format(value.normalize(), "f") if value == value.to_integral() else str(value)
    if isinstance(value, datetime):
        return value.strftime("%Y-%m-%d %H:%M:%S")
    if isinstance(value, date):
        return value.strftime("%Y-%m-%d")
    return str(value)


def _json_cell(value) -> str:
    """jsonb-массив → строка JSON (фронт делает JSON.parse по этим колонкам)."""
    if value is None:
        return "[]"
    if isinstance(value, str):
        return value
    return json.dumps(value, ensure_ascii=False)


def _csv_response(header, rows, *, delimiter=",", json_cols=None) -> Response:
    json_cols = json_cols or set()
    buf = io.StringIO()
    writer = csv.writer(buf, delimiter=delimiter, lineterminator="\n", quoting=csv.QUOTE_MINIMAL)
    writer.writerow(header)
    for row in rows:
        writer.writerow(
            _json_cell(v) if i in json_cols else _scalar(v) for i, v in enumerate(row)
        )
    return Response(content=buf.getvalue(), media_type="text/csv; charset=utf-8")


# ── эндпоинты данных ─────────────────────────────────────────────────────────
@api.get("/declarations.csv")
def declarations_csv() -> Response:
    _, rows = db.fetch_rows(queries.DECLARATIONS)
    return _csv_response(["дата", "регион", "продукт", "группа продуктов", "объем"], rows)


@api.get("/announcements.csv")
def announcements_csv() -> Response:
    _, rows = db.fetch_rows(queries.ANNOUNCEMENTS)
    return _csv_response(["дата", "регион", "продукт", "группа продуктов", "кол-во"], rows)


@api.get("/news.csv")
def news_csv() -> Response:
    _, rows = db.fetch_rows(queries.NEWS)
    return _csv_response(["дата", "регион", "продукт", "группа продуктов", "кол-во", "топ"], rows)


@api.get("/events.csv")
def events_csv() -> Response:
    _, rows = db.fetch_rows(queries.EVENTS)
    header = [
        "id", "title", "summary", "sigma", "news_count", "sources_count", "views",
        "date_from", "date_to", "tags", "topics", "regions", "products", "created_at",
    ]
    return _csv_response(header, rows, delimiter=";", json_cols={9, 10, 11, 12})


@api.get("/topics_daily.csv")
def topics_daily_csv() -> Response:
    _, rows = db.fetch_rows(queries.TOPICS_DAILY)
    return _csv_response(["bucket_date", "topic", "topic_norm", "news_count"], rows, delimiter=";")


@api.get("/manifest.json")
def manifest() -> JSONResponse:
    return JSONResponse({
        "declarations": "declarations.csv",
        "announcements": "announcements.csv",
        "news": "news.csv",
        "events": "events.csv",
        "topics": "topics_daily.csv",
    })


@api.get("/health")
def api_health() -> JSONResponse:
    return _health()


@app.get("/health")
def root_health() -> JSONResponse:
    return _health()


def _health() -> JSONResponse:
    try:
        ok = db.ping()
        return JSONResponse({"status": "ok" if ok else "degraded", "db": ok})
    except Exception as err:  # noqa: BLE001
        return JSONResponse({"status": "error", "db": False, "detail": str(err)}, status_code=503)


app.include_router(api)
