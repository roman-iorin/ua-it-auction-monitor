"""Робота з базою даних SQLite для UA IT Auction Monitor."""

import sqlite3
from pathlib import Path


def get_connection(db_path, read_only=False):
    """Відкрити наявну базу з контролем зовнішніх ключів."""
    path = Path(db_path).resolve()
    if not path.is_file():
        raise FileNotFoundError(f"Базу даних не знайдено: {path}")

    mode = "ro" if read_only else "rw"
    conn = sqlite3.connect(f"{path.as_uri()}?mode={mode}", uri=True, timeout=30)
    try:
        conn.execute("pragma foreign_keys = on")
        conn.row_factory = sqlite3.Row
        return conn
    except Exception:
        conn.close()
        raise


def initialize_sync_tables(conn):
    """Створити службові таблиці, якщо їх ще немає."""
    conn.execute("""
        create table if not exists sync_state (
            source text primary key not null,
            last_cursor text,
            last_success_at text,
            updated_at text not null default current_timestamp
        )
    """)
    conn.execute("""
        create table if not exists sync_log (
            id integer primary key,
            source text not null,
            started_at text not null default current_timestamp,
            finished_at text,
            start_cursor text,
            end_cursor text,
            pages_loaded integer not null default 0,
            records_received integer not null default 0,
            records_inserted integer not null default 0,
            records_updated integer not null default 0,
            status text not null default 'running'
                check (status in ('running', 'success', 'error', 'interrupted')),
            error_message text
        )
    """)
    conn.execute("""
        create index if not exists idx_sync_log_source_started
        on sync_log(source, started_at)
    """)


def get_sync_cursor(conn, source):
    """Повернути збережений курсор або None для нового джерела."""
    row = conn.execute(
        "select last_cursor from sync_state where source = ?",
        (source,),
    ).fetchone()
    return row[0] if row is not None else None


def save_sync_cursor(conn, source, cursor):
    """Зберегти курсор. Транзакцію підтверджує код, що викликає функцію."""
    conn.execute(
        """
        insert into sync_state (
            source, last_cursor, last_success_at, updated_at
        )
        values (?, ?, current_timestamp, current_timestamp)
        on conflict(source) do update set
            last_cursor = excluded.last_cursor,
            last_success_at = current_timestamp,
            updated_at = current_timestamp
    """,
        (source, cursor),
    )
