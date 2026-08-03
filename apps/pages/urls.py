from django.urls import path
from . import views

urlpatterns = [
    path("", views.home, name="home"),
    path("dashboard/", views.dashboard, name="dashboard"),
    path("about/", views.about, name="about"),
    path("contacts/", views.contacts, name="contacts"),
    path("yefvv/", views.yefvv, name="yefvv"),
]
