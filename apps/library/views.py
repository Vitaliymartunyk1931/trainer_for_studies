"""Бібліотека навчальних матеріалів."""

from django.contrib.auth.decorators import login_required
from django.http import Http404
from django.shortcuts import render

from apps.quiz import store


@login_required
def index(request):
    exam_code = request.GET.get("exam") or ""
    search = request.GET.get("q") or ""
    items = store.materials(exam_code=exam_code or None, search=search or None)
    exam_titles = {e["code"]: e["title"] for e in store.exams()}
    for m in items:
        m["exam_title"] = exam_titles.get(m.get("exam"), m.get("exam"))
    return render(
        request,
        "library/index.html",
        {
            "materials": items,
            "exams": store.exams(),
            "filters": {"exam": exam_code, "q": search},
        },
    )


@login_required
def read(request, slug: str):
    m = store.material(slug)
    if not m:
        raise Http404("Матеріал не знайдено")
    exam_titles = {e["code"]: e["title"] for e in store.exams()}
    m["exam_title"] = exam_titles.get(m.get("exam"), m.get("exam"))
    others = [x for x in store.materials(exam_code=m.get("exam")) if x["slug"] != slug][:4]
    return render(request, "library/read.html", {"m": m, "others": others})
