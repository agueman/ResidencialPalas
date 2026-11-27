from django.contrib import messages
from django.contrib.auth import login
from django.contrib.auth.views import LoginView
from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied
from django.shortcuts import get_object_or_404, redirect, render

from .forms import RegistroForm, ReservaForm
from .models import Reserva


class LoginViewPersonalizada(LoginView):
    template_name = "reservas/login.html"
    redirect_authenticated_user = True


def registro(request):
    if request.user.is_authenticated:
        return redirect("reservas:lista")

    if request.method == "POST":
        form = RegistroForm(request.POST)
        if form.is_valid():
            usuario = form.save()
            login(request, usuario)
            messages.success(request, "Registro completado. Ya puedes reservar pistas.")
            return redirect("reservas:lista")
    else:
        form = RegistroForm()

    return render(request, "reservas/registro.html", {"form": form})


@login_required
def lista_reservas(request):
    reservas = Reserva.objects.select_related("pista", "usuario").all()
    return render(
        request,
        "reservas/lista.html",
        {"reservas": reservas},
    )


@login_required
def crear_reserva(request):
    if request.method == "POST":
        form = ReservaForm(request.POST)
        if form.is_valid():
            reserva = form.save(commit=False)
            reserva.usuario = request.user
            reserva.full_clean()
            reserva.save()
            messages.success(request, "Reserva creada correctamente.")
            return redirect("reservas:lista")
    else:
        form = ReservaForm()

    return render(request, "reservas/formulario.html", {"form": form})


@login_required
def cancelar_reserva(request, pk):
    reserva = get_object_or_404(Reserva, pk=pk)
    if reserva.usuario != request.user:
        raise PermissionDenied("Solo puedes cancelar tus propias reservas.")

    if request.method == "POST":
        reserva.delete()
        messages.success(request, "Reserva cancelada.")
        return redirect("reservas:lista")

    return render(request, "reservas/cancelar.html", {"reserva": reserva})
