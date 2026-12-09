from django.urls import path

from . import views

app_name = "reports"
urlpatterns = [
    path("", views.index, name="index"),
    path("rp_followup_03/", views.followup_03, name="followup_03"),
    path("rp_followup_03/excel/", views.followup_03_excel, name="followup_03_excel"),
]
