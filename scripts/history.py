"""Optional network import. No requests on import or during notebook execution."""

import argparse
from contextlib import closing
from datetime import date
import sqlite3
from .database import initialize_sync_tables
from .demo import ROOT
from it_monitor.engine import run_sync
from it_monitor.main import HISTORY, DB, cursor, SOURCE


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--start", required=True, type=date.fromisoformat)
    parser.add_argument("--pages", type=int, default=1)
    args = parser.parse_args()
    if not 1 <= args.pages <= 500:
        parser.error("Use 1 to 500 pages")
    DB.parent.mkdir(exist_ok=True)
    with closing(sqlite3.connect(DB)) as conn:
        conn.row_factory = sqlite3.Row
        conn.executescript((ROOT / "sql/00_schema.sql").read_text(encoding="utf8"))
        initialize_sync_tables(conn)
        if cursor(conn, SOURCE):
            parser.error("Weekly sync already started")
        print(
            run_sync(
                conn, source=HISTORY, start=args.start.isoformat(), max_pages=args.pages
            )
        )


if __name__ == "__main__":
    main()
