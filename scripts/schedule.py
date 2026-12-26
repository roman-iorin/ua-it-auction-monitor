"""Перевірки о 09:00 за Києвом / Weekly and multi-day schedules."""

import pandas as pd
from .demo import ROOT

ZONE = "Europe/Kyiv"


def cohort(conn):
    d = pd.read_sql_query((ROOT / "sql/02_cohort.sql").read_text(encoding="utf8"), conn)
    for col in ("date_published", "tender_deadline", "auction_date"):
        d[col] = pd.to_datetime(d[col], utc=True, format="ISO8601", errors="coerce")
    return d[d.tender_deadline > d.date_published].reset_index(drop=True)


def weekday_hours(start, end):
    start, end = start.tz_convert(ZONE), end.tz_convert(ZONE)
    day = start.normalize()
    total = 0.0
    while day < end:
        following = day + pd.DateOffset(days=1)
        if day.weekday() < 5:
            total += (min(following, end) - max(day, start)).total_seconds() / 3600
        day = following
    return total


def simulate(d):
    if d.empty:
        raise ValueError("No valid publication windows")
    start = d.date_published.min().tz_convert(ZONE).date()
    end = d.tender_deadline.max().tz_convert(ZONE).date()
    calendar = (
        (
            pd.date_range(start - pd.Timedelta(days=30), end + pd.Timedelta(days=31))
            + pd.Timedelta(hours=9)
        )
        .tz_localize(ZONE)
        .tz_convert("UTC")
    )
    runs = []
    for step in (1, 3, 5, 7, 10, 14, 30):
        for offset in range(step):
            times = calendar[offset::step]
            seen = times[times.searchsorted(d.date_published)]
            hours = (d.tender_deadline - seen).dt.total_seconds() / 3600
            row = dict(
                interval_days=step,
                offset=offset,
                detected_percent=100 * (hours > 0).mean(),
                at_least_24h=100 * (hours >= 24).mean(),
                at_least_72h=100 * (hours >= 72).mean(),
                missed=int((hours <= 0).sum()),
            )
            if step == 7:
                available = pd.Series(
                    [weekday_hours(a, b) for a, b in zip(seen, d.tender_deadline)]
                )
                row.update(
                    weekday=times[0].tz_convert(ZONE).day_name(),
                    weekday_48h=100 * (available >= 48).mean(),
                    median_hours=available.median(),
                )
            runs.append(row)
    return pd.DataFrame(runs)
