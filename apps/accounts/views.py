"""Реєстрація, вхід, вихід і профіль користувача."""

from django.contrib import messages
from django.contrib.auth import login, logout
from django.contrib.auth.decorators import login_required
from django.contrib.auth.forms import AuthenticationForm, UserCreationForm
from django.shortcuts import redirect, render

from apps.quiz import store


class SignUpForm(UserCreationForm):
    """Реєстрація з українськими підписами полів."""

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["username"].label = "Ім'я користувача"
        self.fields["username"].help_text = "Літери, цифри та символи @ . + - _"
        self.fields["password1"].label = "Пароль"
        self.fields["password1"].help_text = "Щонайменше 6 символів, не лише цифри."
        self.fields["password2"].label = "Пароль ще раз"
        self.fields["password2"].help_text = "Введіть той самий пароль для перевірки."
        for field in self.fields.values():
            field.widget.attrs.update({"class": "input"})


def register(request):
    if request.user.is_authenticated:
        return redirect("pages:dashboard")

    form = SignUpForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        user = form.save()
        login(request, user)
        messages.success(request, f"Вітаємо, {user.username}. Обліковий запис створено.")
        return redirect("pages:dashboard")

    return render(request, "accounts/register.html", {"form": form})


def sign_in(request):
    if request.user.is_authenticated:
        return redirect("pages:dashboard")

    form = AuthenticationForm(request, data=request.POST or None)
    form.fields["username"].label = "Ім'я користувача"
    form.fields["password"].label = "Пароль"
    for field in form.fields.values():
        field.widget.attrs.update({"class": "input"})

    if request.method == "POST" and form.is_valid():
        login(request, form.get_user())
        messages.success(request, "Вхід виконано.")
        return redirect(request.GET.get("next") or "pages:dashboard")

    return render(request, "accounts/login.html", {"form": form})


def sign_out(request):
    logout(request)
    messages.info(request, "Ви вийшли з облікового запису.")
    return redirect("pages:home")


@login_required
def profile(request):
    stats = store.user_stats(request.user.username)
    return render(request, "accounts/profile.html", {"stats": stats})
