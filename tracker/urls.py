from django.urls import path

from . import views

urlpatterns = [
    path("", views.dashboard, name="dashboard"),
    path("applications/", views.ApplicationListView.as_view(), name="application_list"),
    path("applications/add/", views.ApplicationCreateView.as_view(), name="application_add"),
    path("applications/<int:pk>/edit/", views.ApplicationUpdateView.as_view(), name="application_edit"),
    path("applications/<int:pk>/delete/", views.ApplicationDeleteView.as_view(), name="application_delete"),
    path("applications/<int:pk>/advance/", views.advance_status, name="application_advance"),
    path("applications/<int:pk>/set-status/<str:status>/", views.set_status, name="application_set_status"),
    path("settings/", views.settings_view, name="settings"),
    path("manifest.json", views.pwa_manifest, name="pwa_manifest"),
    path("sw.js", views.service_worker_view, name="service_worker"),
    path("offline/", views.offline_page, name="offline"),
    path("applications/export.csv", views.export_csv, name="export_csv"),
    path("applications/import/", views.import_csv, name="import_csv"),
]
