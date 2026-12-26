"""Формування локального звіту Excel без макросів."""

from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment
from openpyxl.utils import get_column_letter
from openpyxl.cell.cell import ILLEGAL_CHARACTERS_RE
from openpyxl.worksheet.datavalidation import DataValidation
from openpyxl.comments import Comment
from openpyxl.worksheet.page import PageMargins
from urllib.parse import quote

navy = "16304C"
teal = "006B60"
blue = "235C89"
gold = "995017"


def fill(color):
    return PatternFill("solid", fgColor=color)


def put(ws, r, c, val):
    if isinstance(val, str):
        val = ILLEGAL_CHARACTERS_RE.sub("", val)[:32000]
    x = ws.cell(r, c, value=val)
    if isinstance(val, str):
        x.data_type = "s"
    return x


HEAD = [
    "Подія",
    "Відбір",
    "До подання • Київ",
    "Годин",
    "Назва лота",
    "Старт, грн",
    "Зміна, %",
    "Аукціон ↗",
    "Рішення",
    "Примітки",
    "Організатор",
    "Регіон",
    "Спроба",
    "Статус",
    "Збіг",
    "Кількість*",
    "Од.",
    "ПДВ включено",
    "Лот",
    "Попередній ↗",
    "Було, грн",
    "Опубліковано • Київ",
    "Змінено • Київ",
    "Фрагмент опису",
]
WIDTH = [
    17,
    18,
    21,
    11,
    52,
    17,
    13,
    31,
    24,
    35,
    38,
    25,
    11,
    24,
    44,
    13,
    12,
    17,
    20,
    31,
    17,
    21,
    21,
    70,
]


def write_book(path, tabs, stamp, mode, scope):
    wb = Workbook()
    wb.remove(wb.active)
    for title, rows, accent, note in tabs:
        ws = wb.create_sheet(title)
        ws.sheet_view.showGridLines = False
        ws.sheet_view.zoomScale = 85
        ws.sheet_properties.pageSetUpPr.fitToPage = True
        ws.page_setup.orientation = "landscape"
        ws.page_setup.fitToWidth = 1
        ws.page_setup.fitToHeight = 0
        ws.print_title_rows = "1:4"
        ws.print_area = f"A1:H{max(5,len(rows)+4)}"
        ws.sheet_properties.tabColor = accent
        for i, width in enumerate(WIDTH, 1):
            ws.column_dimensions[get_column_letter(i)].width = width
        for r, txt, color in [
            (
                1,
                f"UA   /   IT AUCTION MONITOR      •      {title.upper()}     /     {len(rows)}",
                navy,
            ),
            (2, f"{mode}     •     {stamp}  Київ     •     {scope}", accent),
            (3, note, "E5EDF4"),
        ]:
            ws.merge_cells(start_row=r, start_column=1, end_row=r, end_column=8)
            x = put(ws, r, 1, txt)
            x.fill = fill(color)
            x.font = Font(
                name="Calibri",
                size=15 if r == 1 else 11,
                bold=r == 1,
                color=navy if r == 3 else "FFFFFF",
            )
            x.alignment = Alignment(vertical="center", indent=1)
            ws.row_dimensions[r].height = 34 if r == 1 else 24
        for i, name in enumerate(HEAD, 1):
            x = put(ws, 4, i, name)
            x.fill = fill(navy)
            x.font = Font(bold=True, color="FFFFFF", size=10)
            x.alignment = Alignment(vertical="center", wrap_text=True)
        ws.row_dimensions[4].height = 32
        ws["P4"].comment = Comment(
            "Лише якщо вся процедура має одну позицію майна. Кількість може позначати лот.",
            "UA IT",
        )
        ws["G4"].comment = Comment(
            "Зміна старту проти процедури за previous_auction_id за однакової валюти та ознаки ПДВ. Перевірте склад майна.",
            "UA IT",
        )
        ws.freeze_panes = "C5"
        for r, values in enumerate(rows, 5):
            ws.row_dimensions[r].height = 59
            for i, val in enumerate(values, 1):
                x = put(ws, r, i, val)
                color = navy
                bg = "F1F6FA" if r % 2 == 0 else "FFFFFF"
                if i in (9, 10):
                    bg = "FFF6DE"
                if i == 2 and val == "Пріоритет":
                    color, bg = teal, "DBF3EA"
                if i == 4 and val is not None and 0 <= val < 48:
                    color, bg = gold, "FFE6CA"
                if i in (8, 20) and val:
                    x.hyperlink = (
                        "https://prozorro.sale/auction/"
                        + quote(str(val), safe="-")
                        + "/"
                    )
                    color = blue
                if i in (6, 21):
                    x.number_format = "#,##0.00"
                if i == 7:
                    x.number_format = "+0.0%;-0.0%;0.0%"
                    if val is not None and val < 0:
                        color = teal
                if i in (3, 22, 23):
                    x.number_format = "dd.mm.yyyy hh:mm"
                x.fill = fill(bg)
                x.font = Font(
                    name="Calibri",
                    size=10,
                    color=color,
                    bold=i in (4, 6, 7),
                    underline="single" if x.hyperlink else None,
                )
                x.alignment = Alignment(
                    vertical="center",
                    wrap_text=i not in (3, 4, 6, 7, 8, 20, 21, 22, 23),
                )
        if not rows:
            ws.merge_cells("A5:E5")
            put(ws, 5, 1, "За цими умовами записів немає.")
        else:
            ws.auto_filter.ref = f"A4:X{4+len(rows)}"
            dv = DataValidation(
                type="list",
                formula1='"Цікавить,Очікую зниження,Запит специфікації,Не цікавить,Не розглянуто"',
                allow_blank=True,
            )
            ws.add_data_validation(dv)
            dv.add(f"I5:I{4+len(rows)}")
    wb.save(path)
