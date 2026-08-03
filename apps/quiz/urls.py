from django.urls import path
from . import views

urlpatterns = [
    path("catalog/", views.catalog, name="catalog"),
    path("start/", views.start, name="start"),
    path("run/<str:aid>/<int:index>/", views.run, name="run"),
    path("result/<str:aid>/", views.result, name="result"),
    path("history/", views.history, name="history"),
    path("errors/", views.errors, name="errors"),
    # адміністратор
    path("manage/questions/", views.admin_questions, name="admin_questions"),
    path("manage/questions/new/", views.admin_edit, name="admin_create"),
    path("manage/questions/<str:qid>/edit/", views.admin_edit, name="admin_edit"),
    path("manage/questions/<str:qid>/delete/", views.admin_delete, name="admin_delete"),
    path("manage/stats/", views.admin_stats, name="admin_stats"),
]
