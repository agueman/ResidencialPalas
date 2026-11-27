from django.contrib.auth.views import LogoutView
from django.urls import path

from . import views

app_name = "reservas"

urlpatterns = [
    path("", views.lista_reservas, name="lista"),
    path("reservas/", views.lista_reservas, name="lista_reservas"),
    path("reservas/nueva/", views.crear_reserva, name="crear"),
    path("reservas/<int:pk>/cancelar/", views.cancelar_reserva, name="cancelar"),
    path("registro/", views.registro, name="registro"),
    path("login/", views.LoginViewPersonalizada.as_view(), name="login"),
    path("logout/", LogoutView.as_view(), name="logout"),
]
