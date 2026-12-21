from django.contrib import admin
from django.contrib.auth import views as auth
from django.urls import path
from hr import views as v
urlpatterns = [
    path("admin/", admin.site.urls),
    path("login/", auth.LoginView.as_view(), name="login"),
    path("logout/", auth.LogoutView.as_view(), name="logout"),
    path("", v.dashboard, name="dashboard"),
    path("api/employees/", v.EmployeeAPI.as_view()),
    path("export/<str:kind>/", v.export, name="export"),
    path("leave/<int:pk>/<str:status>/", v.decide, name="decide"),
    path("<slug:slug>/", v.listing, name="list"),
    path("<slug:slug>/add/", v.edit, name="add"),
    path("<slug:slug>/<int:pk>/", v.edit, name="edit"),
    path("<slug:slug>/<int:pk>/delete/", v.delete, name="delete"),
]
