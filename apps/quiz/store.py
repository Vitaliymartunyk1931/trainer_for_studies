"""
JSON-сховище тренажера.

Етап 1: усі дані контенту лежать у файлах ``data/*.json``.
Модуль навмисно повторює логіку майбутніх Django-моделей, тому перехід
на PostgreSQL зведеться до заміни функцій цього файлу на ORM-запити.

Структура даних
---------------
content.json
    exams      — іспити (ЄВІ англійська, ЄВІ ТЗНК, ЄВВ)
    blocks     — блоки в межах іспиту (Matching, Grammar, Логіка…)
    topics     — теми в межах блоку
    trap_types — типи пасток (дистракторів)
    anchors    — якорі-протиотрути
    questions  — питання з варіантами відповідей

attempts.json
    attempts   — спроби проходження тестів

materials.json
    materials  — навчальні матеріали для читання
"""

from __future__ import annotations

import json
import threading
import uuid
from datetime import datetime
from pathlib import Path
from typing import Any

from django.conf import settings

_LOCK = threading.Lock()

CONTENT_FILE = "content.json"
ATTEMPTS_FILE = "attempts.json"
MATERIALS_FILE = "materials.json"


# ---------------------------------------------------------------- низький рівень
def _path(filename: str) -> Path:
    return Path(settings.DATA_DIR) / filename


def read(filename: str) -> dict[str, Any]:
    """Прочитати JSON-файл. Якщо файлу немає — повернути порожню структуру."""
    path = _path(filename)
    if not path.exists():
        return {}
    with path.open(encoding="utf-8") as fh:
        return json.load(fh)


def write(filename: str, data: dict[str, Any]) -> None:
    """Записати JSON-файл атомарно (через тимчасовий файл)."""
    path = _path(filename)
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(".tmp")
    with _LOCK:
        with tmp.open("w", encoding="utf-8") as fh:
            json.dump(data, fh, ensure_ascii=False, indent=2)
        tmp.replace(path)


def new_id(prefix: str) -> str:
    return f"{prefix}_{uuid.uuid4().hex[:10]}"


def now() -> str:
    return datetime.now().isoformat(timespec="seconds")


# ---------------------------------------------------------------- довідники
def exams() -> list[dict]:
    return read(CONTENT_FILE).get("exams", [])


def exam(code: str) -> dict | None:
    return next((e for e in exams() if e["code"] == code), None)


def blocks(exam_code: str | None = None) -> list[dict]:
    items = read(CONTENT_FILE).get("blocks", [])
    if exam_code:
        items = [b for b in items if b["exam"] == exam_code]
    return items


def block(code: str) -> dict | None:
    return next((b for b in blocks() if b["code"] == code), None)


def topics(block_code: str | None = None) -> list[dict]:
    items = read(CONTENT_FILE).get("topics", [])
    if block_code:
        items = [t for t in items if t["block"] == block_code]
    return items


def trap_types() -> list[dict]:
    return read(CONTENT_FILE).get("trap_types", [])


def trap_type(code: str) -> dict | None:
    return next((t for t in trap_types() if t["code"] == code), None)


def anchors() -> list[dict]:
    return read(CONTENT_FILE).get("anchors", [])


def anchor(code: str) -> dict | None:
    return next((a for a in anchors() if a["code"] == code), None)


# ---------------------------------------------------------------- питання
def questions(
    exam_code: str | None = None,
    block_code: str | None = None,
    topic_code: str | None = None,
    search: str | None = None,
    difficulty: int | None = None,
) -> list[dict]:
    """Список питань із фільтрами. Порожні фільтри ігноруються."""
    items = read(CONTENT_FILE).get("questions", [])

    if exam_code:
        items = [q for q in items if q.get("exam") == exam_code]
    if block_code:
        items = [q for q in items if q.get("block") == block_code]
    if topic_code:
        items = [q for q in items if q.get("topic") == topic_code]
    if difficulty:
        items = [q for q in items if int(q.get("difficulty", 2)) == int(difficulty)]
    if search:
        needle = search.strip().lower()
        items = [
            q
            for q in items
            if needle in q.get("text", "").lower()
            or needle in q.get("explanation", "").lower()
            or any(needle in o.get("text", "").lower() for o in q.get("options", []))
        ]
    return items


def question(qid: str) -> dict | None:
    return next((q for q in questions() if q["id"] == qid), None)


def save_question(payload: dict) -> dict:
    """Створити або оновити питання. Повертає збережений запис."""
    data = read(CONTENT_FILE)
    items = data.setdefault("questions", [])

    qid = payload.get("id") or new_id("q")
    payload["id"] = qid

    for index, existing in enumerate(items):
        if existing["id"] == qid:
            payload.setdefault("created", existing.get("created", now()))
            payload["updated"] = now()
            items[index] = payload
            break
    else:
        payload["created"] = now()
        payload["updated"] = now()
        items.append(payload)

    write(CONTENT_FILE, data)
    return payload


def delete_question(qid: str) -> bool:
    data = read(CONTENT_FILE)
    items = data.get("questions", [])
    remaining = [q for q in items if q["id"] != qid]
    if len(remaining) == len(items):
        return False
    data["questions"] = remaining
    write(CONTENT_FILE, data)
    return True


# ---------------------------------------------------------------- спроби
def attempts(username: str | None = None) -> list[dict]:
    items = read(ATTEMPTS_FILE).get("attempts", [])
    if username:
        items = [a for a in items if a.get("user") == username]
    return sorted(items, key=lambda a: a.get("finished") or "", reverse=True)


def attempt(aid: str) -> dict | None:
    return next((a for a in attempts() if a["id"] == aid), None)


def save_attempt(payload: dict) -> dict:
    data = read(ATTEMPTS_FILE)
    items = data.setdefault("attempts", [])
    aid = payload.get("id") or new_id("att")
    payload["id"] = aid

    for index, existing in enumerate(items):
        if existing["id"] == aid:
            items[index] = payload
            break
    else:
        items.append(payload)

    write(ATTEMPTS_FILE, data)
    return payload


# ---------------------------------------------------------------- статистика
def user_stats(username: str) -> dict:
    """Зведена статистика користувача для дашборда."""
    done = [a for a in attempts(username) if a.get("finished")]
    if not done:
        return {
            "attempts": 0,
            "answered": 0,
            "correct": 0,
            "accuracy": 0,
            "best": 0,
            "last": 0,
            "trend": 0,
            "by_cause": {},
            "weak_blocks": [],
        }

    answered = sum(len(a.get("answers", [])) for a in done)
    correct = sum(
        1 for a in done for ans in a.get("answers", []) if ans.get("correct")
    )
    scores = [a.get("score", 0) for a in done]

    # розподіл причин помилок
    by_cause: dict[str, int] = {}
    for a in done:
        for ans in a.get("answers", []):
            if not ans.get("correct"):
                cause = ans.get("cause") or "unknown"
                by_cause[cause] = by_cause.get(cause, 0) + 1

    # найслабші блоки
    per_block: dict[str, list[int]] = {}
    for a in done:
        for ans in a.get("answers", []):
            q = question(ans.get("question_id", ""))
            if not q:
                continue
            per_block.setdefault(q.get("block", "—"), []).append(
                1 if ans.get("correct") else 0
            )
    weak = [
        {
            "block": code,
            "title": (block(code) or {}).get("title", code),
            "accuracy": round(sum(v) / len(v) * 100),
            "total": len(v),
        }
        for code, v in per_block.items()
        if v
    ]
    weak.sort(key=lambda x: x["accuracy"])

    trend = 0
    if len(scores) >= 2:
        trend = scores[0] - scores[1]

    return {
        "attempts": len(done),
        "answered": answered,
        "correct": correct,
        "accuracy": round(correct / answered * 100) if answered else 0,
        "best": max(scores),
        "last": scores[0],
        "trend": trend,
        "by_cause": by_cause,
        "weak_blocks": weak[:4],
    }


def error_log(username: str) -> list[dict]:
    """Зошит помилок: усі неправильні відповіді з якорями."""
    rows = []
    for a in attempts(username):
        if not a.get("finished"):
            continue
        for ans in a.get("answers", []):
            if ans.get("correct"):
                continue
            q = question(ans.get("question_id", ""))
            if not q:
                continue
            rows.append(
                {
                    "attempt_id": a["id"],
                    "date": a.get("finished", "")[:10],
                    "question": q,
                    "chosen": ans.get("chosen"),
                    "cause": ans.get("cause"),
                    "trap": trap_type(q.get("trap_type", "")),
                    "anchor": anchor(q.get("anchor", "")),
                }
            )
    return rows


# ---------------------------------------------------------------- матеріали
def materials(
    exam_code: str | None = None, search: str | None = None
) -> list[dict]:
    items = read(MATERIALS_FILE).get("materials", [])
    if exam_code:
        items = [m for m in items if m.get("exam") == exam_code]
    if search:
        needle = search.strip().lower()
        items = [
            m
            for m in items
            if needle in m.get("title", "").lower()
            or needle in m.get("summary", "").lower()
            or needle in m.get("body", "").lower()
        ]
    return items


def material(slug: str) -> dict | None:
    return next((m for m in materials() if m["slug"] == slug), None)
