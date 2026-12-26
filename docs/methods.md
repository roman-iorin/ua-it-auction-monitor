# Evidence and limitations / Дані й обмеження

[Prozorro.Sale](https://prozorro.sale/opendata/) · [API client](../scripts/api_client.py) · [SQL extracts](../sql/03_snapshot.sql)

Public GET requests to the byDateModified endpoint returned up to 100 records per page. The client pauses between pages and uses the last timestamp inclusively. A full page with no cursor progress stops ingestion. A transaction covers the page and cursor. The database keeps the latest observed version per procedure.

Вибірка охоплює останні зміни за рік. Система фіксує останню отриману версію процедури. Завантаження сторінки та курсор зберігаються разом. Повна сторінка без просування курсора зупиняє процес.

## Frozen evidence / Збережені результати

The CSVs preserve tables or selected columns from the original notebook outputs. Percentages are rounded to two decimals. Cell indexes below refer to the original research files before editing, starting at zero.

| File | Source | Grain / Одиниця |
|---|---|---|
| [monthly](../data/monthly.csv) | 03, cell 48 | Month of last modification / Місяць останньої зміни |
| [coverage](../data/coverage.csv) | 04, cells 2 and 6 | Distinct procedures / Унікальні процедури |
| [cav](../data/cav.csv) | 04, cell 4 | One code / Код CAV |
| [offers](../data/offers.csv) | 04, cell 19 | Nova Poshta, 30000000-9, UAH / Вибірка одного продавця |
| [frequency](../data/frequency.csv) | 04, cell 51 | Mean across offsets / Середнє за зсувами |
| [calendar](../data/calendar.csv) | 04, cell 53 | Calendar hours / Календарні години |
| [weekdays](../data/weekdays.csv) | 04, cell 59 | Hours excluding weekends / Години без вихідних |

The six-prefix screen covers 1,254 items in 1,210 procedures. Code-level distinct counts overlap. The 260-procedure cohort uses a different definition and includes code 30000000-9. The live monitor uses both text and codes. These populations cannot be interpreted as successive funnel stages. The 873 procedures with a reference are not a count of unique physical lots.

Широкий відбір, вибірка для моделювання та робочий фільтр мають різні критерії. Підсумки за кодами можуть повторно враховувати одну процедуру. Номер лота може повторюватися в різних продавців. Посилання на попередній аукціон іноді веде до початку серії.

## Backtest / Моделювання

Use a **copy** of the annual backup as `database/annual.db` in this repository and run notebook 04. [Cohort SQL](../sql/02_cohort.sql) selects each procedure once. [Simulation](../scripts/schedule.py) keeps positive submission windows and checks at 09:00 Europe/Kyiv. For each interval it tests every possible calendar-day offset, 70 schedules in all. A check exactly at closing is late. No holiday or office-hour adjustment is applied. Early cancellations, API latency and actual response times are not modelled. Running against the current API cannot recreate the identical historical snapshot.

Скопіюйте річну резервну базу як `database/annual.db` і запустіть блокнот 04. Перевірка рівно в момент завершення прийому запізнюється. Вихідні вилучено лише в окремому розрахунку. У моделі немає свят, робочого розкладу продавця, раннього скасування торгів чи затримок API. Без бази блокнот показує збережені показники й тестує алгоритм на прикладі.

Charts 01–03 are original exports. Run `python -m scripts.chart` to regenerate chart 04 from the bundled offers. The diagram shows the two core tables. Sync state, logs and deferred records are internal service tables.

Перші три графіки збережено з дослідження. Четвертий будується з таблиці пропозицій. Діаграма показує дві основні таблиці. Службові таблиці містять курсор, журнал та відкладені записи.

## Local inputs / Локальні дані

All four notebooks run offline by default. Archive labels identify excerpts from the original outputs in `data/evidence`. Timings in those excerpts refer to the original run. Notebook 04 also plots the monitoring comparisons inline. For a local replay, place copies of the optional inputs below in the repository. Keep the originals unchanged.

Усі блокноти за замовчуванням працюють без мережі. Позначка «Архів» вказує на фрагмент початкового результату з `data/evidence`. Час виконання в цих фрагментах стосується початкового запуску. Блокнот 04 також будує графіки моніторингу. Для повторення розрахунків можна додати копії файлів.

| Path / Шлях | Purpose / Призначення |
|---|---|
| `data/private/auctions_extended.json` | Original 1,981 procedures for notebooks 01–03 / Початкові 1 981 процедура для блокнотів 01–03 |
| `database/pilot.db` | Matching pilot database for regression checks in 03 / Відповідна пілотна база для перевірки перетворень у 03 |
| `database/annual.db` | Annual snapshot with 137,041 procedures for 03–04 / Річний зріз із 137 041 процедурою для 03–04 |

Enable network examples with `online=True` only for a live replay. Review notebook outputs before publishing local runs. Ignoring private input files in Git does not hide data printed inside a notebook.

Для мережевих прикладів увімкніть `online=True`. Перед публікацією локальних запусків перевірте вивід комірок. Git може зберегти дані всередині блокнота, навіть якщо файли з вхідними даними виключено.
