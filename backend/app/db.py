"""Пул подключений к PostgreSQL и хелпер для чтения строк."""
import threading
import time

import psycopg2
from psycopg2.pool import ThreadedConnectionPool

from . import config

_pool: ThreadedConnectionPool | None = None
_lock = threading.Lock()


def _ensure_pool() -> ThreadedConnectionPool:
    global _pool
    if _pool is not None:
        return _pool
    with _lock:
        if _pool is not None:
            return _pool
        last_err: Exception | None = None
        # БД удалённая — даём несколько попыток на старте контейнера.
        for attempt in range(10):
            try:
                _pool = ThreadedConnectionPool(
                    config.DB_POOL_MIN,
                    config.DB_POOL_MAX,
                    dsn=config.PG_CONNINFO,
                    connect_timeout=10,
                    options="-c statement_timeout=30000",
                )
                return _pool
            except Exception as err:  # noqa: BLE001
                last_err = err
                time.sleep(min(2 * (attempt + 1), 10))
        raise RuntimeError(f"Не удалось подключиться к БД: {last_err}")


def fetch_rows(query: str, params: tuple | None = None) -> tuple[list[str], list[tuple]]:
    """Выполнить SELECT, вернуть (имена колонок, строки)."""
    pool = _ensure_pool()
    conn = pool.getconn()
    try:
        conn.set_session(readonly=True, autocommit=True)
        with conn.cursor() as cur:
            cur.execute(query, params)
            columns = [desc[0] for desc in cur.description]
            rows = cur.fetchall()
        return columns, rows
    except psycopg2.Error:
        # Соединение могло протухнуть — выбрасываем его из пула.
        try:
            pool.putconn(conn, close=True)
        except Exception:  # noqa: BLE001
            pass
        conn = None
        raise
    finally:
        if conn is not None:
            pool.putconn(conn)


def ping() -> bool:
    cols, rows = fetch_rows("SELECT 1")
    return bool(rows)
