"""Публічні сторінки та дашборд."""

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.shortcuts import redirect, render

from apps.quiz import store


def home(request):
    """Головна: коротко про тренажер і точка входу."""
    return render(
        request,
        "pages/home.html",
        {
            "exams": store.exams(),
            "question_count": len(store.questions()),
            "material_count": len(store.materials()),
        },
    )


@login_required
def dashboard(request):
    """Робочий стіл користувача: показники, слабкі місця, швидкі дії."""
    stats = store.user_stats(request.user.username)
    recent = store.attempts(request.user.username)[:5]
    exam_titles = {e["code"]: e["title"] for e in store.exams()}
    for a in recent:
        a["exam_title"] = exam_titles.get(a.get("exam"), "Змішаний")

    cause_labels = {
        "unknown_material": "Не знав матеріалу",
        "trap": "Пастка",
        "rush": "Поспіх",
        "changed_answer": "Змінив відповідь",
        "unknown": "Без причини",
    }
    causes = [
        {"label": cause_labels.get(k, k), "count": v}
        for k, v in sorted(stats["by_cause"].items(), key=lambda i: -i[1])
    ]

    return render(
        request,
        "pages/dashboard.html",
        {
            "stats": stats,
            "recent": recent,
            "causes": causes,
            "exams": store.exams(),
        },
    )


def about(request):
    return render(request, "pages/about.html")


def contacts(request):
    """Сторінка контактів із простою формою зворотного зв'язку."""
    if request.method == "POST":
        name = (request.POST.get("name") or "").strip()
        email = (request.POST.get("email") or "").strip()
        text = (request.POST.get("message") or "").strip()
        if not (name and email and text):
            messages.error(request, "Заповніть усі поля, щоб надіслати повідомлення.")
        else:
            # Етап 2: надсилання листа або запис у БД.
            messages.success(request, "Повідомлення надіслано. Відповімо на вашу пошту.")
            return redirect("pages:contacts")
    return render(request, "pages/contacts.html")


YEFVV_DIRECTIONS = [
    {"title": "Облік та фінанси",
     "note": "Для спеціальностей обліку, оподаткування, фінансів і банківської справи."},
    {"title": "Управління та адміністрування",
     "note": "Менеджмент, публічне управління, адміністрування організацій."},
    {"title": "Право та міжнародне право",
     "note": "Правознавство і міжнародно-правові спеціальності."},
    {"title": "Інформаційні технології",
     "note": "Комп'ютерні науки, інженерія програмного забезпечення, кібербезпека."},
    {"title": "Економіка та міжнародна економіка",
     "note": "Економічна теорія, прикладна та міжнародна економіка."},
    {"title": "Політологія та міжнародні відносини",
     "note": "Політичні науки, міжнародні відносини, зовнішня політика."},
    {"title": "Психологія та соціологія",
     "note": "Загальна психологія та соціологічні спеціальності."},
    {"title": "Педагогіка та психологія",
     "note": "Освітні програми педагогічного спрямування."},
    {"title": "Мовознавство",
     "note": "Філологія, прикладна лінгвістика, переклад."},
    {"title": "Історія мистецтва",
     "note": "Мистецтвознавство та історія мистецтв."},
]


def yefvv(request):
    """Заглушка напряму ЄФВВ із переліком предметних спрямувань."""
    return render(
        request,
        "pages/yefvv.html",
        {"directions": YEFVV_DIRECTIONS, "exams": store.exams()},
    )
