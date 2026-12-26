"""Правила відбору. Кожна позиція перевіряється окремо."""

import json
import re
from pathlib import Path

RULES = json.loads(
    Path(__file__).with_name("rules.json").read_text(encoding="utf-8-sig")
)


def clean(s):
    return (
        (s or "")
        .casefold()
        .replace("’", "'")
        .replace("ʼ", "'")
        .replace("‘", "'")
        .replace("`", "'")
    )


CORE = re.compile(
    r"ноут[ -]?бук|лептоп|ультрабук|нетбук|портативн\w* комп|настільн\w* комп|"
    r"системн\w* блок|системни[кй] пк|моноблок(?!ов)|робоч\w* станці|персональн\w* комп|"
    r"think ?(?:pad|book|centre|station)|ideapad|elite ?(?:book|desk)|pro ?(?:book|desk)|"
    r"optiplex|latitude|dell[ -]+precision|zbook|vostro|inspiron|macbook|макбук|"
    r"\b(?:laptop|notebook|ssd|nvme|ddr[345]|sodimm|geforce|radeon|ryzen|xeon)\b|"
    r"відео ?карт|видео ?карт|оперативн\w* пам|твердотіл|жорстк\w* диск|"
    r"\b[iі][3579][ -]?\d{4,5}[a-z]{0,2}\d?\b|poweredge|proliant",
    re.I,
)
EXTRA = re.compile(
    r"брухт списаної техніки|комп['ь]?ютер|оргтехні|офісн\w* (?:та комп|технік)|\bсервер(?:и|а|ів|ний|не)?\b|"
    r"\bмонітор(?:и|ів|а)?\b|лазерн\w* (?:принтер|бфп)|laserjet|\bбфп\b|\bмфу\b|"
    r"безперебійного живлення|\bдбж\b|\bups\b|комутатор|маршрутизатор|мережев\w* обладнан"
)
NOISE = re.compile(
    r"банкомат|^клавіатур[аи]\s*[-–]|смартфон|мобільн\w* телефон|iphone|айфон|термо ?принтер|чеков\w* принтер|"
    r"принтер (?:чеков|для друку етикет)|фіскальн\w* реєстратор|сканер\w* штрих|"
    r"\bтзд\b|термінал\w* збору даних|відпрацьован\w*.{0,25}акумулятор|"
    r"чохол|чехол|накладка на клавіатуру|сумк\w* для ноут|гарнітур|валідатор|"
    r"\bманіпулятор|usb-хаб|ігров\w* автомат"
)
MIXED = re.compile(
    r"брухт|вторинн\w* сировин|непридатн|списан|майнов\w* комплекс|нерухом|банкрут|будівл|земельн\w* ділян"
)
OTHER = re.compile(
    r"ноутбук\w* (?:та|і|[0-9])|(?:та|і|[,;])\s*(?:ноутбук|системн\w* блок|монітор|комп'ютер)|комп'ютерн\w* (?:та |офісн\w* )?технік"
)


def classify(a, items):
    method = clean(a["selling_method"])
    if "propertylease" in method or "landrental" in method:
        return None
    title, desc = clean(a["title"]), clean(a["description"])
    custom = [clean(x) for x in RULES["додаткові_фрази"] if x.strip()]

    def hit(s):
        word = next((x for x in custom if x in s), None)
        m = CORE.search(s) or EXTRA.search(s)
        return word or (m.group() if m else "")

    def noisy(s):
        return bool(NOISE.search(s) and not OTHER.search(s))

    evidence = []
    for i in items:
        code = i["classification_id"] if i["classification_scheme"] == "CAV" else ""
        code = code or ""
        s = clean(i["description"])
        denied = code in RULES["виключені_коди"]
        if noisy(s) or (
            denied
            and not CORE.search(s)
            and not OTHER.search(s)
            and not CORE.search(title)
        ):
            continue
        main = code in RULES["основні_коди"]
        signal = hit(s)
        if (
            signal
            or main
            or code in RULES["додаткові_коди"]
            or code.startswith(tuple(RULES["групи"]))
        ):
            evidence.append((signal, main, code, s))
    if noisy(title):
        if not (
            OTHER.search(desc)
            or any(x[0] and (len(items) > 1 or OTHER.search(x[3])) for x in evidence)
        ):
            return None
    if (
        not evidence
        and items
        and all(
            noisy(clean(i["description"]))
            or i["classification_id"] in RULES["виключені_коди"]
            for i in items
        )
    ):
        if not OTHER.search(title + " " + desc):
            return None
    direct = hit(title)
    body = hit(desc)
    if not direct and not body and not evidence:
        return None
    reasons = []
    if direct:
        reasons.append("Назва • " + direct)
    if body:
        reasons.append("Опис • " + body)
    for word, main, code, s in evidence:
        if word:
            reasons.append("Майно • " + word)
        if code:
            reasons.append("Код • " + code)
    strong = bool(CORE.search(title)) or any(x[1] for x in evidence)
    if MIXED.search(title + " " + desc[:250]) or noisy(title):
        strong = False
    return (
        "Пріоритет" if strong else "Переглянути",
        " / ".join(dict.fromkeys(reasons))[:350],
    )
