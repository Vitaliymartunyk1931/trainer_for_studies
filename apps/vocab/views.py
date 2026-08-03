"""Словник: перегляд, тренування карток, керування."""

from __future__ import annotations

from django.contrib import messages
from django.contrib.auth.decorators import login_required, user_passes_test
from django.http import Http404
from django.shortcuts import redirect, render

from apps.quiz import store as quiz_store

from . import store


def _staff(user):
    return user.is_authenticated and user.is_staff


@login_required
def index(request):
    """Список слів із пошуком і фільтром за колодою."""
    deck_code = request.GET.get("deck") or ""
    exam_code = request.GET.get("exam") or ""
    search = request.GET.get("q") or ""

    items = store.cards(
        deck_code=deck_code or None,
        exam_code=exam_code or None,
        search=search or None,
    )

    rows = {p["card"]: p for p in store.progress_rows(request.user.username)}
    deck_titles = {d["code"]: d["title"] for d in store.decks()}
    stamp = store.today()

    for c in items:
        p = rows.get(c["id"])
        c["deck_title"] = deck_titles.get(c.get("deck"), c.get("deck"))
        if p is None:
            c["state"] = "new"
            c["state_label"] = "Нове"
        elif p.get("interval", 0) >= 21:
            c["state"] = "known"
            c["state_label"] = "Засвоєно"
        elif p.get("due", stamp) <= stamp:
            c["state"] = "due"
            c["state_label"] = "На повторення"
        else:
            c["state"] = "learning"
            c["state_label"] = f"Через {p.get('interval', 1)} дн."

    return render(
        request,
        "vocab/index.html",
        {
            "cards": items,
            "decks": store.decks(exam_code or None),
            "exams": quiz_store.exams(),
            "stats": store.vocab_stats(request.user.username, deck_code or None),
            "filters": {"deck": deck_code, "exam": exam_code, "q": search},
        },
    )


@login_required
def train(request):
    """Тренування карток: показ → згадування → оцінка."""
    deck_code = request.GET.get("deck") or ""
    queue = store.due_cards(request.user.username, deck_code or None)

    if request.method == "POST":
        card_id = request.POST.get("card")
        grade = request.POST.get("grade")
        if card_id and grade:
            store.review(request.user.username, card_id, grade)
        target = f"{request.path}?deck={deck_code}" if deck_code else request.path
        return redirect(target)

    stats = store.vocab_stats(request.user.username, deck_code or None)

    if not queue:
        return render(
            request,
            "vocab/train.html",
            {"card": None, "stats": stats, "deck_code": deck_code,
             "decks": store.decks()},
        )

    current = queue[0]
    deck_obj = store.deck(current.get("deck", ""))

    return render(
        request,
        "vocab/train.html",
        {
            "card": current,
            "deck_title": (deck_obj or {}).get("title", ""),
            "left": len(queue),
            "grades": store.GRADES,
            "stats": stats,
            "deck_code": deck_code,
            "decks": store.decks(),
        },
    )


@user_passes_test(_staff, login_url="accounts:login")
def edit(request, cid: str | None = None):
    """Створення або редагування картки (для адміністратора)."""
    c = store.card(cid) if cid else None
    if cid and not c:
        raise Http404("Картку не знайдено")

    if request.method == "POST":
        front = (request.POST.get("front") or "").strip()
        back = (request.POST.get("back") or "").strip()

        if not front or not back:
            messages.error(request, "Заповніть обидві сторони картки.")
        else:
            payload = {
                "id": cid or "",
                "deck": request.POST.get("deck", ""),
                "front": front,
                "back": back,
                "example": (request.POST.get("example") or "").strip(),
                "note": (request.POST.get("note") or "").strip(),
            }
            if not payload["id"]:
                payload.pop("id")
            store.save_card(payload)
            messages.success(request, "Картку збережено.")
            return redirect("vocab:index")

    return render(request, "vocab/edit.html", {"c": c, "decks": store.decks()})


@user_passes_test(_staff, login_url="accounts:login")
def delete(request, cid: str):
    if request.method == "POST":
        if store.delete_card(cid):
            messages.success(request, "Картку видалено.")
        else:
            messages.error(request, "Картку не знайдено.")
    return redirect("vocab:index")
