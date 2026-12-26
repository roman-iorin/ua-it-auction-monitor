"""Перевірки на синтетичних даних, без доступу до робочої БД."""

from tempfile import TemporaryDirectory
from contextlib import closing
from pathlib import Path
import sqlite3
from it_monitor.backups import maintain, copies
from it_monitor.selection import classify

with TemporaryDirectory() as tmp, closing(sqlite3.connect(":memory:")) as conn:
    folder = Path(tmp)
    for name in ("auctions", "items", "sync_state", "sync_log"):
        conn.execute(f"create table {name}(id)")
    other = [
        "auctions_annual_2026.db",
        "auctions_backup_2026.db",
        "auctions.db",
        "before_monitor_notes.db",
        "before_monitor_20260000_120000_000000.db",
    ]
    for name in other:
        (folder / name).write_bytes(b"keep")
    maintain(conn, folder, first=True)
    fresh = copies(folder)
    assert len(fresh) == 1
    maintain(conn, folder, first=False)
    assert copies(folder) == fresh
    for day in range(1, 5):
        path = folder / f"before_monitor_2025010{day}_120000_000000.db"
        with closing(sqlite3.connect(path)) as db:
            conn.backup(db)
    path.write_bytes(b"broken")
    maintain(conn, folder, first=False)
    assert len(copies(folder)) == 5
    path.unlink()
    maintain(conn, folder, first=False)
    assert len(copies(folder)) == 2 and "20250103" in copies(folder)[1].name
    assert all((folder / name).read_bytes() == b"keep" for name in other)
for title, expected in [
    ("насос моноблоковий електричний", False),
    ("Моноблоки HP", True),
]:
    assert (
        bool(classify(dict(selling_method="", title=title, description=""), []))
        == expected
    )
print("OK")
