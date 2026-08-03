"""
Сховище словника з інтервальним повторенням.

Алгоритм SM-2 (спрощений): кожна картка має інтервал у днях, коефіцієнт
легкості та дату наступного показу. Правильна відповідь збільшує інтервал,
помилка — скидає його на початок.

Файли
-----
data/vocab.json     — колоди й картки (спільні для всіх)
data/progress.json  — прогрес кожного користувача за картками
"""

from __future__ import annotations

from datetime import date, timedelta

from apps.quiz.store import new_id, now, read, write

VOCAB_FILE = "vocab.json"
PROGRESS_FILE = "progress.json"

# Оцінки, які ставить користувач під час тренування
GRADES = [
    ("again", "Не згадав", 0),
    ("hard", "Згадав важко", 3),
    ("good", "Знаю", 4),
    ("easy", "Знаю впевнено", 5),
]
GRADE_LABELS = {code: label for code, label, _ in GRADES}
GRADE_VALUES = {code: value for code, _, value in GRADES}


def today() -> str:
    return date.today().isoformat()


# ---------------------------------------------------------------- колоди
def decks(exam_code: str | None = None) -> list[dict]:
    items = read(VOCAB_FILE).get("decks", [])
    if exam_code:
        items = [d for d in items if d.get("exam") == exam_code]
    return items


def deck(code: str) -> dict | None:
    return next((d for d in decks() if d["code"] == code), None)


# ---------------------------------------------------------------- картки
def cards(
    deck_code: str | None = None,
    exam_code: str | None = None,
    search: str | None = None,
) -> list[dict]:
    items = read(VOCAB_FILE).get("cards", [])

    if deck_code:
        items = [c for c in items if c.get("deck") == deck_code]
    if exam_code:
        codes = {d["code"] for d in decks(exam_code)}
        items = [c for c in items if c.get("deck") in codes]
    if search:
        needle = search.strip().lower()
        items = [
            c
            for c in items
            if needle in c.get("front", "").lower()
            or needle in c.get("back", "").lower()
            or needle in c.get("example", "").lower()
            or needle in c.get("note", "").lower()
        ]
    return items


def card(cid: str) -> dict | None:
    return next((c for c in cards() if c["id"] == cid), None)


def save_card(payload: dict) -> dict:
    data = read(VOCAB_FILE)
    items = data.setdefault("cards", [])

    cid = payload.get("id") or new_id("v")
    payload["id"] = cid

    for index, existing in enumerate(items):
        if existing["id"] == cid:
            payload.setdefault("created", existing.get("created", now()))
            payload["updated"] = now()
            items[index] = payload
            break
    else:
        payload["created"] = now()
        payload["updated"] = now()
        items.append(payload)

    write(VOCAB_FILE, data)
    return payload


def delete_card(cid: str) -> bool:
    data = read(VOCAB_FILE)
    items = data.get("cards", [])
    remaining = [c for c in items if c["id"] != cid]
    if len(remaining) == len(items):
        return False
    data["cards"] = remaining
    write(VOCAB_FILE, data)

    # прибираємо й прогрес за цією карткою
    pdata = read(PROGRESS_FILE)
    pdata["progress"] = [
        p for p in pdata.get("progress", []) if p.get("card") != cid
    ]
    write(PROGRESS_FILE, pdata)
    return True


# ---------------------------------------------------------------- прогрес
def progress_rows(username: str) -> list[dict]:
    return [
        p for p in read(PROGRESS_FILE).get("progress", []) if p.get("user") == username
    ]


def progress_for(username: str, card_id: str) -> dict | None:
    return next((p for p in progress_rows(username) if p["card"] == card_id), None)


def save_progress(row: dict) -> dict:
    data = read(PROGRESS_FILE)
    items = data.setdefault("progress", [])
    for index, existing in enumerate(items):
        if existing["user"] == row["user"] and existing["card"] == row["card"]:
            items[index] = row
            break
    else:
        items.append(row)
    write(PROGRESS_FILE, data)
    return row


def review(username: str, card_id: str, grade: str) -> dict:
    """
    Оновити картку за алгоритмом SM-2.

    grade: again | hard | good | easy
    """
    value = GRADE_VALUES.get(grade, 4)
    row = progress_for(username, card_id) or {
        "user": username,
        "card": card_id,
        "ease": 2.5,
        "interval": 0,
        "reps": 0,
        "lapses": 0,
        "due": today(),
        "last": None,
    }

    if value < 3:
        # не згадав — повертаємо на початок
        row["reps"] = 0
        row["interval"] = 0
        row["lapses"] = row.get("lapses", 0) + 1
        next_days = 0  # показати ще сьогодні
    else:
        row["reps"] = row.get("reps", 0) + 1
        if row["reps"] == 1:
            row["interval"] = 1
        elif row["reps"] == 2:
            row["interval"] = 4
        else:
            row["interval"] = max(1, round(row["interval"] * row["ease"]))

        # коефіцієнт легкості за формулою SM-2
        ease = row["ease"] + (0.1 - (5 - value) * (0.08 + (5 - value) * 0.02))
        row["ease"] = round(max(1.3, min(3.0, ease)), 2)
        next_days = row["interval"]

    row["due"] = (date.today() + timedelta(days=next_days)).isoformat()
    row["last"] = now()
    save_progress(row)
    return row


def due_cards(username: str, deck_code: str | None = None) -> list[dict]:
    """Картки, які час повторити: нові та ті, чия дата вже настала."""
    pool = cards(deck_code=deck_code)
    rows = {p["card"]: p for p in progress_rows(username)}
    stamp = today()

    result = []
    for c in pool:
        p = rows.get(c["id"])
        if p is None or p.get("due", stamp) <= stamp:
            c = dict(c)
            c["progress"] = p
            result.append(c)

    # спершу нові, потім прострочені
    result.sort(key=lambda c: (c["progress"] is not None, c.get("front", "")))
    return result


def vocab_stats(username: str, deck_code: str | None = None) -> dict:
    pool = cards(deck_code=deck_code)
    rows = {p["card"]: p for p in progress_rows(username)}
    stamp = today()

    new = learning = known = 0
    for c in pool:
        p = rows.get(c["id"])
        if p is None:
            new += 1
        elif p.get("interval", 0) >= 21:
            known += 1
        else:
            learning += 1

    return {
        "total": len(pool),
        "new": new,
        "learning": learning,
        "known": known,
        "due": len(due_cards(username, deck_code)),
        "progress_pct": round(known / len(pool) * 100) if pool else 0,
    }
