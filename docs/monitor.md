# Running locally / Локальний запуск

## Offline checks / Перевірки без мережі

Run from the repository root after installing requirements. Tests use synthetic data and temporary files. No production database is required.

Після встановлення залежностей запустіть з кореня проєкту. Тести перевіряють логіку пошуку, Excel, відновлення після помилки, SQL та обмеження кількості копій.

```bash
python -m tests.test_pipeline
python -m tests.test_monitor
python -m tests.test_backup_limit
```

## Optional live mode / Робота з API за бажанням

Keep the portfolio and the working monitor in separate folders. Do not run concurrent writers. For an existing installation, continue using the original Windows launchers there. The commands below are for a separate repository.

Зберігайте портфоліо окремо від робочої версії. Не запускайте два завантаження одночасно. Для чинної інсталяції залиште попередні BAT-файли. Наступні команди стосуються окремої копії.

1. **Initialise / Початкове завантаження.** For a fresh database, choose a recent UTC date with available records. Replace the example date. Repeat to resume from the saved cursor until caught up. The first command issues network requests. Для нової бази замініть дату початку. Повторюйте до отримання останньої сторінки. Курсор має пріоритет над датою.
2. **Preview / Перевірка.** Scan the local database without updating the cursor. Перегляньте результати без зміни бази.
3. **Live / Оновлення.** Run manually when needed. The first live run backs up the database. The monitor keeps at most two automatic copies after successful verification. Other backups remain untouched. Запускайте вручну. Перший запуск створює копію. Після перевірки зберігаються дві останні автоматичні копії.

```bash
python -m scripts.history --start 2026-12-12 --pages 50
python -m it_monitor.main --mode preview
python -m it_monitor.main --mode live
```

The monitor requires a saved history cursor. A run reaching the page limit can resume. Use the history command only before starting weekly updates. Live mode writes to database/auctions.db and reports/. The checkpoint is updated after the Excel file is saved. New workbooks retain unchanged open candidates. Manual notes are local to each workbook.

Потрібен збережений історичний курсор. Після початку щотижневих оновлень використовуйте лише режим live. Відкриті процедури можуть повторюватись із позначкою «Без змін». Нотатки з Excel автоматично не переносяться.

Treat open status as a review signal. Verify participation, deadline, inventory and VAT on the platform. Deferred payloads and free text may contain personal data. Keep local databases, reports and backups private. The tool never bids or contacts sellers.

Статус у звіті потребує перевірки на майданчику. Не публікуйте локальні бази, звіти й копії. Описи та відкладені записи можуть містити персональні дані. Програма не робить ставок і не надсилає повідомлень.
