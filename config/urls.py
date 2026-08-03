from django.contrib import admin
from django.urls import path, include

urlpatterns = [
    path("django-admin/", admin.site.urls),
    path("", include(("apps.pages.urls", "pages"), namespace="pages")),
    path("accounts/", include(("apps.accounts.urls", "accounts"), namespace="accounts")),
    path("quiz/", include(("apps.quiz.urls", "quiz"), namespace="quiz")),
    path("library/", include(("apps.library.urls", "library"), namespace="library")),
    path("vocab/", include(("apps.vocab.urls", "vocab"), namespace="vocab")),
]
