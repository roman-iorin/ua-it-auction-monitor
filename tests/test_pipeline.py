from contextlib import closing
from scripts.demo import ROOT, database, pages, replay
from scripts.schedule import simulate, cohort, weekday_hours
from scripts.database import get_sync_cursor
import pandas as pd

with closing(database()) as c:
    p = pages()
    p[1].records[-1]["items"][0].pop("id")
    try:
        replay(c, batch=p)
    except KeyError as e:
        assert e.args == ("id",)
    else:
        raise AssertionError("Expected failure")
    assert get_sync_cursor(c, "demo") == p[0].next_cursor
    assert replay(c, batch=pages()[1:])["inserted"] == 1
    assert replay(c, "repeat")["unchanged"] == 4
    assert not c.execute("pragma foreign_key_check").fetchall()
    for sql in [
        q
        for path in (ROOT / "sql").glob("0[13]*.sql")
        for q in path.read_text(encoding="utf8").split(";")
    ]:
        if sql.strip():
            c.execute(sql).fetchall()
    assert len(simulate(cohort(c))) == 70
    p = pages()
    del p[0].records[0]["items"]
    replay(c, "missing", p)
    assert c.execute("select count(*) from sync_deferred_items").fetchone()[0] == 1
    assert c.execute("select count(*) from items").fetchone()[0] == 4

for friday in ("2026-03-27", "2026-10-23"):
    t = pd.Timestamp(friday + " 09:00", tz="Europe/Kyiv")
    assert weekday_hours(t, t + pd.DateOffset(days=3)) == 24
print("OK")
