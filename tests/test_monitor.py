"""Перевірка на ізольованій тестовій базі без HTTP."""

import tempfile, sqlite3
from pathlib import Path
from datetime import datetime, timezone
from openpyxl import load_workbook
from it_monitor import main as m
from it_monitor.selection import classify
import json


def test():
    for name, code, want in [
        ("Ноутбуки Lenovo ThinkPad / ThinkBook", "30000000-9", True),
        ("Термопринтер Zebra", "30174000-9", False),
        ("Мобільні телефони Apple iPhone", "32250000-0", False),
        ("Смартфон Zebra", "30216130-6", False),
        ("Банкомат", "30123200-9", False),
        ("Відпрацьовані акумулятори", "31440000-2", False),
        ("Мобільний фіскальний реєстратор", "30213100-6", False),
        ("Накладка на клавіатуру до MacBook", "30237200-1", False),
        ("Dell Precision 3550", "30000000-9", True),
        ("Precision • насадки для щітки", "123", False),
        ("Сервер Dell-PowerEdge R720", "32500000-8", True),
        ("Брухт списаної техніки • Latitude", "14920000-6", True),
        ("Лазерний принтер", "30232110-8", True),
        ("Комутатор", "32420000-3", True),
        ("Комп’ютерна техніка, що була у використанні", "30236000-2", True),
    ]:
        a = dict(selling_method="basicSell-english", title=name, description="")
        items = [
            dict(classification_id=code, classification_scheme="CAV", description=name)
        ]
        assert bool(classify(a, items)) == want, name
    with tempfile.TemporaryDirectory() as folder:
        m.REPORTS = Path(folder)
        m.STATE = m.REPORTS / "state.json"
        c = sqlite3.connect(":memory:")
        c.row_factory = sqlite3.Row
        c.executescript("""
        create table auctions(id,auction_id,previous_auction_id,lot_id,title,description,organizer,selling_method,status,starting_price,currency,vat_included,tender_attempts,date_published,date_modified,tender_deadline);
        create table items(auction_ref,classification_id,classification_scheme,description,region,quantity,unit_name);
        create table sync_state(source,last_cursor);
        create table sync_deferred_items(auction_id,modified,reason);
        insert into sync_state values ('prozorro_history_2025_2026','2026-12-18T09:00:00Z');
        insert into auctions values(1,'TEST-1',null,'1','Ноутбуки','HP','A','basicSell','unsuccessful',10000,'UAH',1,1,'2026-12-12T10:00:00Z','2026-12-18T09:00:00Z','2026-12-17T15:00:00Z');
        insert into auctions values(2,'TEST-2','TEST-1','1','=Ноутбуки','HP','A','basicSell','active_tendering',8000,'UAH',1,2,'2026-12-19T10:00:00Z','2026-12-19T10:00:00Z','2026-12-24T15:00:00Z');
        insert into items values (2,'30123200-9','CAV','Банкомат','Київ',1,'шт');
        insert into items values (2,'30213100-6','CAV','Ноутбук','Київ',5,'шт');
        insert into sync_deferred_items values('TEST-3','2026-12-19T10:00:00Z','missing');
        """)
        now = datetime(2026, 12, 22, tzinfo=timezone.utc)
        path = m.make_report(c, now, True, {})
        assert not m.STATE.exists()
        w = load_workbook(path)
        sh = w["Відкриті"]
        assert sh.max_row == 5 and sh["E5"].data_type == "s" and sh["P5"].value is None
        assert round(sh["G5"].value, 3) == -0.2 and sh["H5"].hyperlink
        assert w["Відкладено"]["H5"].value == "TEST-3"
        w.close()
        m.make_report(c, now, False, {})
        state = json.loads(m.STATE.read_text())
        assert len(state["shown"]) == 2
        path = m.make_report(c, now, False, state)
        w = load_workbook(path)
        assert w["Відкриті"]["A5"].value.startswith("Без змін")
        assert not w["Інші зміни"]["H5"].value
        w.close()
        c.close()
    print("OK")


if __name__ == "__main__":
    test()
