"""Обмеження кількості копій, створених монітором."""

from contextlib import closing
from datetime import datetime
from pathlib import Path
import re
import sqlite3
import tempfile

KEEP = 2
FORMAT = "before_monitor_%Y%m%d_%H%M%S_%f.db"
NAME = re.compile(r"before_monitor_[0-9]{8}_[0-9]{6}_[0-9]{6}\.db")


def copies(folder):
    result = []
    for p in folder.iterdir():
        if not NAME.fullmatch(p.name) or p.is_symlink() or not p.is_file():
            continue
        try:
            datetime.strptime(p.name, FORMAT)
        except ValueError:
            continue
        result.append(p)
    return sorted(result, reverse=True)


def verify(conn):
    if conn.execute("pragma quick_check").fetchall() != [("ok",)]:
        raise RuntimeError("Помилка перевірки резервної копії")
    for table in ("auctions", "items", "sync_state", "sync_log"):
        conn.execute(f"select 1 from {table} limit 1").fetchone()


def maintain(conn, folder, *, first):
    folder = Path(folder)
    if not first and not folder.exists():
        return
    folder.mkdir(exist_ok=True)
    if folder.is_symlink() or getattr(folder, "is_junction", lambda: False)():
        raise RuntimeError("Перевірте шлях backups")
    if first:
        target = folder / datetime.now().strftime(FORMAT)
        with tempfile.TemporaryDirectory(dir=folder) as tmp:
            part = Path(tmp) / "copy.db"
            with closing(sqlite3.connect(part)) as dest:
                conn.backup(dest)
                verify(dest)
            if target.exists():
                raise FileExistsError(target)
            part.rename(target)
        print("Резервна копія:", target, flush=True)
    files = copies(folder)
    if len(files) <= KEEP:
        return
    try:
        for p in files[:KEEP]:
            with closing(
                sqlite3.connect(p.resolve().as_uri() + "?mode=ro", uri=True)
            ) as db:
                verify(db)
    except (sqlite3.Error, RuntimeError, OSError) as exc:
        print("Очищення пропущено. Перевірте резервні копії:", exc)
        return
    for p in files[KEEP:]:
        if p.is_symlink() or any(
            Path(str(p) + suffix).exists() for suffix in ("-wal", "-shm", "-journal")
        ):
            print("Пропущено файл:", p)
            continue
        try:
            p.unlink()
            print("Видалено стару копію монітора:", p.name)
        except OSError as exc:
            print("Не вдалося видалити копію:", exc)
