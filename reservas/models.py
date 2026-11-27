from django.contrib.auth.models import User
from django.core.exceptions import ValidationError
from django.db import models
from django.db.models import Q


class Pista(models.Model):
    nombre: str = models.CharField(max_length=100)
    techada: bool = models.BooleanField(default=False)
    activa: bool = models.BooleanField(default=True)

    class Meta:
        ordering = ["nombre"]

    def __str__(self) -> str:
        return self.nombre


class Reserva(models.Model):
    pista: Pista = models.ForeignKey(
        Pista,
        on_delete=models.CASCADE,
        related_name="reservas",
    )
    usuario: User = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name="reservas",
    )
    fecha = models.DateField()
    hora_inicio = models.TimeField()
    hora_fin = models.TimeField()

    class Meta:
        ordering = ["fecha", "hora_inicio", "pista__nombre"]

    def __str__(self) -> str:
        return f"{self.pista} - {self.fecha} {self.hora_inicio}-{self.hora_fin}"

    def duracion_minutos(self) -> int:
        inicio = self.hora_inicio.hour * 60 + self.hora_inicio.minute
        fin = self.hora_fin.hour * 60 + self.hora_fin.minute
        return fin - inicio

    def clean(self) -> None:
        super().clean()

        if self.hora_inicio and self.hora_fin and self.hora_fin <= self.hora_inicio:
            raise ValidationError(
                {"hora_fin": "La hora de fin debe ser posterior a la hora de inicio."}
            )

        if not all((self.pista, self.fecha, self.hora_inicio, self.hora_fin)):
            return

        solapamiento = Reserva.objects.filter(
            pista=self.pista,
            fecha=self.fecha,
        ).filter(
            Q(hora_inicio__lte=self.hora_fin, hora_fin__gte=self.hora_inicio)
        )

        if self.pk:
            solapamiento = solapamiento.exclude(pk=self.pk)

        if solapamiento.exists():
            raise ValidationError(
                "La pista ya está reservada en ese tramo horario."
            )
