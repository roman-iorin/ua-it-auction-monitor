# UA IT Auction Monitor

[Українська версія](README_UA.md) · [Market analysis](notebooks/04_it_market_analysis.ipynb) · [Methods & data](docs/methods.md)

**Can public auctions supply a used-computer reseller with regular laptop inventory?**

I would keep Prozorro.Sale as a supplementary channel and review it on Thursdays at 09:00 Kyiv time. Listings often combine unrelated equipment, omit model details or repeat the same inventory. A short review queue makes occasional opportunities worth checking. The evidence is insufficient to forecast monthly supply or resale margin.

## What the data shows

| Question | Finding | Implication |
|---|---|---|
| How large was the search space? | 137,041 procedures and 141,016 item rows in the annual snapshot | Count procedures separately from items. |
| Does a broad category screen help? | 1,210 procedures (0.88%) across six CAV prefixes | Review descriptions for missed lots and irrelevant matches. |
| Can listings stand in for inventory? | Eight laptop listings from one seller grouped into five likely lots | Counting every listing inflates advertised volume from 91 to 107 units. |
| How frequently should a buyer check? | Weekly checks detected all 260 sampled procedures before closing. Ten-day checks averaged 86.81%. | A weekly review balances effort and coverage in this sample. |

![Eight listings grouped into five lots with their starting prices](docs/charts/04_laptop_batches.png)

The largest batch held 58 of the 91 advertised units. One lot, Sale-293, started at UAH 18,703.32 and later at UAH 3,740.66. No sale proceeds or device condition can be inferred from those starting prices.

## Which day leaves time to contact a seller?

At 09:00 Kyiv time, Thursday left at least 48 hours excluding weekends for **220 of 260** procedures (84.62%). Nights count. Forty procedures fell short. For 72 calendar hours including weekends, Friday led at 93.46%. These are retrospective comparisons on a mixed-equipment cohort. Actual seller availability and cancellations can reduce the time available.

![Weekly monitoring by weekday, excluding weekends](docs/charts/03_monitoring_business_days.png)

[Interval comparison](docs/charts/01_monitoring_frequency.png) · [Calendar hours by weekday](docs/charts/02_monitoring_weekday.png) · [Core database tables](docs/er_diagram_v1.png)

## Explore offline

Use Python 3.12 or 3.13 in a dedicated environment. Run from the repository root.

```bash
python -m pip install -r requirements.txt
python -m notebook
```

| Notebook | Purpose |
|---|---|
| [01 · API](notebooks/01_api_exploration.ipynb) | Explore the API, test page boundaries and screen nested items using saved results or live requests. |
| [02 · Database](notebooks/02_database_design.ipynb) | Build an in-memory schema and explore validation, normalization and reconciliation of pilot data. |
| [03 · History](notebooks/03_historical_data.ipynb) | Simulate rollback, resume, replay and inspect real monthly counts. |
| [04 · Market](notebooks/04_it_market_analysis.ipynb) | Analyse actual extracts and compare monitoring schedules. |

Every notebook runs independently. Historical tables are frozen extracts. Real row-level dates for the 260-procedure backtest are excluded. The ingestion tests use synthetic pages. Notebook 04 redraws charts from saved aggregates by default. See [reproduction instructions](docs/methods.md) to rerun with a local snapshot.

## Implementation

[API client](scripts/api_client.py) → [normalisation](scripts/data_transform.py) → [page transactions](it_monitor/engine.py) → [SQLite](sql/00_schema.sql) → [screening](it_monitor/selection.py) → [Excel review](it_monitor/report.py)

[14 exploratory queries](sql/01_it_auction_analysis.sql) · [Monitor setup and checks](docs/monitor.md)

Source: [Prozorro.Sale open data](https://prozorro.sale/opendata/). The snapshot includes procedures last modified from 19 December 2025 through 18 December 2026 UTC. Publication dates may be earlier.
