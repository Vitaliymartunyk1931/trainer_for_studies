from django.urls import path
from . import views

urlpatterns = [
    path("", views.index, name="index"),
    path("train/", views.train, name="train"),
    path("new/", views.edit, name="create"),
    path("<str:cid>/edit/", views.edit, name="edit"),
    path("<str:cid>/delete/", views.delete, name="delete"),
]
