from django import forms
from django.contrib.auth.forms import UserCreationForm
from django.contrib.auth.models import User
from django.core.exceptions import ValidationError

from .models import Pista, Reserva


class RegistroForm(UserCreationForm):
    class Meta(UserCreationForm.Meta):
        model = User
        fields = ("username",)


class ReservaForm(forms.ModelForm):
    pista = forms.ModelChoiceField(
        queryset=Pista.objects.filter(activa=True),
        label="Pista",
    )

    class Meta:
        model = Reserva
        fields = ("pista", "fecha", "hora_inicio", "hora_fin")
        widgets = {
            "fecha": forms.DateInput(attrs={"type": "date"}),
            "hora_inicio": forms.TimeInput(attrs={"type": "time"}),
            "hora_fin": forms.TimeInput(attrs={"type": "time"}),
        }

    def clean(self):
        cleaned_data = super().clean()
        instancia = Reserva(
            pista=cleaned_data.get("pista"),
            usuario=None,
            fecha=cleaned_data.get("fecha"),
            hora_inicio=cleaned_data.get("hora_inicio"),
            hora_fin=cleaned_data.get("hora_fin"),
        )
        try:
            instancia.full_clean(exclude=["usuario"])
        except ValidationError as error:
            raise forms.ValidationError(error.messages)
        return cleaned_data
