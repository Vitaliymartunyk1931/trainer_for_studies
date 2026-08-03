"""Тести, результати, зошит помилок і панель адміністратора."""

from __future__ import annotations

import random

from django.contrib import messages
from django.contrib.auth.decorators import login_required, user_passes_test
from django.http import Http404
from django.shortcuts import get_object_or_404, redirect, render

from . import store

CAUSES = [
    ("unknown_material", "Не знав матеріалу"),
    ("trap", "Потрапив у пастку"),
    ("rush", "Поспішив, неуважність"),
    ("changed_answer", "Змінив правильну відповідь"),
]
CAUSE_LABELS = dict(CAUSES)


def _staff(user):
    return user.is_authenticated and user.is_staff


# --------------------------------------------------------------------- каталог
@login_required
def catalog(request):
    """Каталог питань із пошуком і фільтрами."""
    exam_code = request.GET.get("exam") or ""
    block_code = request.GET.get("block") or ""
    difficulty = request.GET.get("difficulty") or ""
    search = request.GET.get("q") or ""

    items = store.questions(
        exam_code=exam_code or None,
        block_code=block_code or None,
        difficulty=int(difficulty) if difficulty.isdigit() else None,
        search=search or None,
    )

    block_titles = {b["code"]: b["title"] for b in store.blocks()}
    exam_titles = {e["code"]: e["title"] for e in store.exams()}
    for q in items:
        q["block_title"] = block_titles.get(q.get("block"), q.get("block"))
        q["exam_title"] = exam_titles.get(q.get("exam"), q.get("exam"))

    return render(
        request,
        "quiz/catalog.html",
        {
            "questions": items,
            "exams": store.exams(),
            "blocks": store.blocks(exam_code or None),
            "filters": {
                "exam": exam_code,
                "block": block_code,
                "difficulty": difficulty,
                "q": search,
            },
        },
    )


# ------------------------------------------------------------------ проходження
@login_required
def start(request):
    """Налаштування нового тесту."""
    if request.method == "POST":
        exam_code = request.POST.get("exam") or None
        block_code = request.POST.get("block") or None
        try:
            limit = max(1, min(100, int(request.POST.get("limit", 10))))
        except ValueError:
            limit = 10

        pool = store.questions(exam_code=exam_code, block_code=block_code)
        if not pool:
            messages.error(request, "За цими параметрами питань не знайдено. Змініть фільтри.")
            return redirect("quiz:start")

        random.shuffle(pool)
        selected = pool[:limit]

        attempt = store.save_attempt(
            {
                "user": request.user.username,
                "exam": exam_code or "",
                "block": block_code or "",
                "started": store.now(),
                "finished": None,
                "question_ids": [q["id"] for q in selected],
                "answers": [],
                "score": 0,
            }
        )
        return redirect("quiz:run", aid=attempt["id"], index=1)

    return render(
        request,
        "quiz/start.html",
        {"exams": store.exams(), "blocks": store.blocks()},
    )


@login_required
def run(request, aid: str, index: int):
    """Одне питання тесту. index — порядковий номер, від 1."""
    attempt = store.attempt(aid)
    if not attempt or attempt["user"] != request.user.username:
        raise Http404("Спробу не знайдено")
    if attempt.get("finished"):
        return redirect("quiz:result", aid=aid)

    ids = attempt["question_ids"]
    total = len(ids)
    if index < 1 or index > total:
        raise Http404("Питання поза межами тесту")

    q = store.question(ids[index - 1])
    if not q:
        raise Http404("Питання не знайдено")

    if request.method == "POST":
        chosen = request.POST.get("choice")
        if not chosen:
            messages.warning(request, "Оберіть варіант відповіді, щоб рухатися далі.")
            return redirect("quiz:run", aid=aid, index=index)

        correct = chosen == q["correct"]
        cause = None if correct else (request.POST.get("cause") or "unknown_material")

        answers = [a for a in attempt["answers"] if a["question_id"] != q["id"]]
        answers.append(
            {
                "question_id": q["id"],
                "chosen": chosen,
                "correct": correct,
                "cause": cause,
                "answered_at": store.now(),
            }
        )
        attempt["answers"] = answers

        if index >= total:
            attempt["finished"] = store.now()
            right = sum(1 for a in answers if a["correct"])
            attempt["score"] = round(right / total * 100) if total else 0
            store.save_attempt(attempt)
            return redirect("quiz:result", aid=aid)

        store.save_attempt(attempt)
        return redirect("quiz:run", aid=aid, index=index + 1)

    given = next((a for a in attempt["answers"] if a["question_id"] == q["id"]), None)

    return render(
        request,
        "quiz/run.html",
        {
            "attempt": attempt,
            "question": q,
            "index": index,
            "total": total,
            "progress": round(index / total * 100),
            "given": given,
            "causes": CAUSES,
            "block_title": (store.block(q.get("block", "")) or {}).get("title", ""),
        },
    )


@login_required
def result(request, aid: str):
    """Підсумок спроби з розбором кожного питання."""
    attempt = store.attempt(aid)
    if not attempt or attempt["user"] != request.user.username:
        raise Http404("Спробу не знайдено")

    rows = []
    for ans in attempt.get("answers", []):
        q = store.question(ans["question_id"])
        if not q:
            continue
        rows.append(
            {
                "question": q,
                "answer": ans,
                "cause_label": CAUSE_LABELS.get(ans.get("cause") or "", ""),
                "trap": store.trap_type(q.get("trap_type", "")),
                "anchor": store.anchor(q.get("anchor", "")),
                "correct_text": next(
                    (o["text"] for o in q["options"] if o["key"] == q["correct"]), ""
                ),
                "chosen_text": next(
                    (o["text"] for o in q["options"] if o["key"] == ans["chosen"]), ""
                ),
            }
        )

    right = sum(1 for r in rows if r["answer"]["correct"])
    return render(
        request,
        "quiz/result.html",
        {
            "attempt": attempt,
            "rows": rows,
            "right": right,
            "total": len(rows),
            "wrong_rows": [r for r in rows if not r["answer"]["correct"]],
        },
    )


@login_required
def history(request):
    """Історія всіх спроб користувача."""
    items = store.attempts(request.user.username)
    exam_titles = {e["code"]: e["title"] for e in store.exams()}
    for a in items:
        a["exam_title"] = exam_titles.get(a.get("exam"), "Змішаний")
        a["right"] = sum(1 for x in a.get("answers", []) if x.get("correct"))
        a["total"] = len(a.get("question_ids", []))
    return render(request, "quiz/history.html", {"attempts": items})


@login_required
def errors(request):
    """Зошит помилок — головна функція тренажера."""
    rows = store.error_log(request.user.username)
    cause_filter = request.GET.get("cause") or ""
    if cause_filter:
        rows = [r for r in rows if r["cause"] == cause_filter]

    counts: dict[str, int] = {}
    for r in store.error_log(request.user.username):
        counts[r["cause"] or "unknown"] = counts.get(r["cause"] or "unknown", 0) + 1

    return render(
        request,
        "quiz/errors.html",
        {
            "rows": rows,
            "causes": CAUSES,
            "counts": counts,
            "cause_labels": CAUSE_LABELS,
            "active_cause": cause_filter,
        },
    )


# ------------------------------------------------------------------ адміністратор
@user_passes_test(_staff, login_url="accounts:login")
def admin_questions(request):
    """Список питань для редагування."""
    search = request.GET.get("q") or ""
    exam_code = request.GET.get("exam") or ""
    items = store.questions(exam_code=exam_code or None, search=search or None)
    block_titles = {b["code"]: b["title"] for b in store.blocks()}
    for q in items:
        q["block_title"] = block_titles.get(q.get("block"), q.get("block"))
    return render(
        request,
        "quiz/admin_list.html",
        {
            "questions": items,
            "exams": store.exams(),
            "filters": {"q": search, "exam": exam_code},
        },
    )


@user_passes_test(_staff, login_url="accounts:login")
def admin_edit(request, qid: str | None = None):
    """Форма створення / редагування питання."""
    q = store.question(qid) if qid else None
    if qid and not q:
        raise Http404("Питання не знайдено")

    if request.method == "POST":
        keys = ["A", "B", "C", "D"]
        options = []
        for key in keys:
            text = (request.POST.get(f"option_{key}") or "").strip()
            if text:
                options.append({"key": key, "text": text})

        if len(options) < 2:
            messages.error(request, "Потрібно щонайменше два варіанти відповіді.")
        else:
            payload = {
                "id": qid or "",
                "exam": request.POST.get("exam", ""),
                "block": request.POST.get("block", ""),
                "topic": request.POST.get("topic", ""),
                "text": (request.POST.get("text") or "").strip(),
                "options": options,
                "correct": request.POST.get("correct", "A"),
                "trap_type": request.POST.get("trap_type", ""),
                "anchor": request.POST.get("anchor", ""),
                "explanation": (request.POST.get("explanation") or "").strip(),
                "difficulty": int(request.POST.get("difficulty", 2)),
            }
            if not payload["id"]:
                payload.pop("id")
            saved = store.save_question(payload)
            messages.success(request, f"Питання збережено ({saved['id']}).")
            return redirect("quiz:admin_questions")

    return render(
        request,
        "quiz/admin_edit.html",
        {
            "q": q,
            "exams": store.exams(),
            "blocks": store.blocks(),
            "topics": store.topics(),
            "trap_types": store.trap_types(),
            "anchors": store.anchors(),
        },
    )


@user_passes_test(_staff, login_url="accounts:login")
def admin_delete(request, qid: str):
    if request.method == "POST":
        if store.delete_question(qid):
            messages.success(request, "Питання видалено.")
        else:
            messages.error(request, "Питання не знайдено.")
    return redirect("quiz:admin_questions")


@user_passes_test(_staff, login_url="accounts:login")
def admin_stats(request):
    """Загальна статистика бази й активності."""
    all_q = store.questions()
    by_exam: dict[str, int] = {}
    by_block: dict[str, int] = {}
    for q in all_q:
        by_exam[q.get("exam", "—")] = by_exam.get(q.get("exam", "—"), 0) + 1
        by_block[q.get("block", "—")] = by_block.get(q.get("block", "—"), 0) + 1

    all_attempts = store.attempts()
    finished = [a for a in all_attempts if a.get("finished")]
    exam_titles = {e["code"]: e["title"] for e in store.exams()}
    block_titles = {b["code"]: b["title"] for b in store.blocks()}

    return render(
        request,
        "quiz/admin_stats.html",
        {
            "total_questions": len(all_q),
            "total_materials": len(store.materials()),
            "total_attempts": len(finished),
            "avg_score": round(
                sum(a.get("score", 0) for a in finished) / len(finished)
            )
            if finished
            else 0,
            "by_exam": [
                {"title": exam_titles.get(k, k), "count": v} for k, v in by_exam.items()
            ],
            "by_block": [
                {"title": block_titles.get(k, k), "count": v}
                for k, v in sorted(by_block.items(), key=lambda i: -i[1])
            ],
            "recent": finished[:10],
        },
    )
