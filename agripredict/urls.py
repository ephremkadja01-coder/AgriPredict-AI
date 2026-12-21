from django.contrib import admin
from django.urls import path

from dashboard import views

urlpatterns = [
    path("admin/", admin.site.urls),
    path("modele-csv/", views.download_csv_template, name="download_csv_template"),
    path("", views.dashboard, name="dashboard"),
]
