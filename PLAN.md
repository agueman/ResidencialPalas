# PLAN.md — Hoja de Ruta de Desarrollo
## PadelUrban · Sistema de Reserva de Pistas de Pádel

> **Versión:** 1.0  
> **Fecha:** 2026-11-27  
> **Autor:** Arquitecto de Software Senior  
> **Proyecto:** Residencial Las Palas — PEC E2 (UF2405)  
> **Metodología:** Vibe Coding iterativo por fases con validación incremental

---

## Estado actual del proyecto

> [!IMPORTANT]
> El proyecto **ya tiene código funcional** en todas las capas. Este documento sirve como:
> 1. **Referencia de lo que se construyó** y por qué se tomó cada decisión
> 2. **Guía de validación** para verificar que cada pieza está correctamente implementada
> 3. **Checklist de entrega** estructurada por fases para la defensa individual

```
Estado por fase:
  Fase 1 — Entorno y proyecto  ████████████  COMPLETA
  Fase 2 — Modelos y POO       ████████████  COMPLETA
  Fase 3 — Autenticación       ████████████  COMPLETA
  Fase 4 — Formularios y CRUD  ████████████  COMPLETA
  Fase 5 — Plantillas UI       ████████████  COMPLETA
```

---

## Fase 1 — Preparación del entorno y proyecto Django

### Objetivo
Establecer una base de proyecto Django reproducible, con entorno virtual aislado, dependencias declaradas y proyecto Django inicializado con la configuración mínima para el contexto español.

### Comandos de referencia

```powershell
# 1. Crear y activar entorno virtual
py -m venv venv
.\venv\Scripts\Activate.ps1

# 2. Instalar dependencias
py -m pip install -r requirements.txt

# 3. Crear proyecto Django (si partimos de cero)
django-admin startproject padelurban .

# 4. Crear aplicación de dominio
py manage.py startapp reservas

# 5. Registrar app en settings.py → INSTALLED_APPS
#    "reservas",

# 6. Configurar localización en settings.py
#    LANGUAGE_CODE = "es-es"
#    TIME_ZONE = "Europe/Madrid"

# 7. Configurar autenticación en settings.py
#    LOGIN_URL = "login"
#    LOGIN_REDIRECT_URL = "reservas:lista"
#    LOGOUT_REDIRECT_URL = "login"
```

### Archivo `requirements.txt`

```
Django>=5.0,<6.0
```

### ✅ Checklist Fase 1

- [ ] `venv/` existe en la raíz del proyecto
- [ ] `py -m pip list` muestra Django 5.x instalado
- [ ] `py manage.py check` devuelve **System check identified no issues**
- [ ] `padelurban/settings.py` tiene `LANGUAGE_CODE = "es-es"` y `TIME_ZONE = "Europe/Madrid"`
- [ ] `padelurban/settings.py` tiene `"reservas"` en `INSTALLED_APPS`
- [ ] `padelurban/settings.py` tiene `LOGIN_URL`, `LOGIN_REDIRECT_URL`, `LOGOUT_REDIRECT_URL`
- [ ] `padelurban/urls.py` incluye `path("", include("reservas.urls"))`

---

## Fase 2 — Modelado de datos y POO (`models.py`)

### Objetivo
Definir las entidades del dominio como clases Python con atributos tipados, aplicar principios POO (encapsulación de lógica de negocio en el modelo), crear el esquema de BD mediante migraciones y registrar los modelos en el panel de administración.

### Estructura de `reservas/models.py`

```python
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
        Pista, on_delete=models.CASCADE, related_name="reservas"
    )
    usuario: User = models.ForeignKey(
        User, on_delete=models.CASCADE, related_name="reservas"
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
        # Guard 1: integridad temporal
        if self.hora_inicio and self.hora_fin and self.hora_fin <= self.hora_inicio:
            raise ValidationError(
                {"hora_fin": "La hora de fin debe ser posterior a la hora de inicio."}
            )
        # Guard 2: anti-solapamiento
        if not all((self.pista_id, self.fecha, self.hora_inicio, self.hora_fin)):
            return
        solapamiento = Reserva.objects.filter(
            pista=self.pista, fecha=self.fecha,
        ).filter(
            Q(hora_inicio__lt=self.hora_fin, hora_fin__gt=self.hora_inicio)
        )
        if self.pk:
            solapamiento = solapamiento.exclude(pk=self.pk)
        if solapamiento.exists():
            raise ValidationError("La pista ya está reservada en ese tramo horario.")
```

### Decisiones de diseño clave

| Decisión | Justificación |
|---|---|
| `on_delete=models.CASCADE` | Si se elimina una pista, se eliminan sus reservas (integridad referencial) |
| `Q(hora_inicio__lt=hora_fin, hora_fin__gt=hora_inicio)` | Algoritmo de detección de solapamiento de intervalos: `A.inicio < B.fin AND A.fin > B.inicio` |
| `exclude(pk=self.pk)` | Permite editar una reserva existente sin que se autodetecte como solapamiento |
| Validación en `clean()` y no en `save()` | Django llama `clean()` desde formularios; `save()` no valida por defecto |

### Comandos de migración

```powershell
# Crear archivo de migración
py manage.py makemigrations reservas

# Revisar SQL generado (opcional pero recomendable)
py manage.py sqlmigrate reservas 0001

# Aplicar migraciones
py manage.py migrate

# Crear superusuario para el panel /admin/
py manage.py createsuperuser
```

### Estructura de `reservas/admin.py`

```python
from django.contrib import admin
from .models import Pista, Reserva

@admin.register(Pista)
class PistaAdmin(admin.ModelAdmin):
    list_display = ("nombre", "techada", "activa")
    list_filter = ("techada", "activa")

@admin.register(Reserva)
class ReservaAdmin(admin.ModelAdmin):
    list_display = ("pista", "usuario", "fecha", "hora_inicio", "hora_fin")
    list_filter = ("fecha", "pista")
```

### ✅ Checklist Fase 2

- [ ] `py manage.py makemigrations` → **No changes detected** (migración ya aplicada)
- [ ] `py manage.py migrate` → **No pending migrations**
- [ ] `Pista` tiene `nombre`, `techada`, `activa`, `__str__()`, `Meta.ordering`
- [ ] `Reserva` tiene `pista (FK)`, `usuario (FK)`, `fecha`, `hora_inicio`, `hora_fin`
- [ ] `Reserva` tiene `__str__()`, `duracion_minutos()`, `clean()`
- [ ] `clean()` lanza `ValidationError` si `hora_fin <= hora_inicio`
- [ ] `clean()` lanza `ValidationError` si existe solapamiento en la misma pista y día
- [ ] Admin muestra `PistaAdmin` y `ReservaAdmin` con `list_display` correcto
- [ ] Desde `/admin/` se pueden crear al menos 2 pistas

---

## Fase 3 — Control de accesos y autenticación

### Objetivo
Implementar el ciclo completo de identidad: registro de nuevos vecinos, inicio de sesión, cierre de sesión y protección de todas las vistas privadas mediante el decorador estándar de Django.

### Mapa de URLs de autenticación

| URL | Nombre | Vista | Descripción |
|---|---|---|---|
| `/registro/` | `reservas:registro` | `registro` (FBV) | Formulario de alta de vecino |
| `/login/` | `reservas:login` | `LoginViewPersonalizada` (CBV) | Formulario de acceso |
| `/logout/` | `reservas:logout` | `LogoutView` (built-in) | Cierre de sesión via POST |

### Estructura de `reservas/forms.py` (parte de autenticación)

```python
from django.contrib.auth.forms import UserCreationForm
from django.contrib.auth.models import User

class RegistroForm(UserCreationForm):
    class Meta(UserCreationForm.Meta):
        model = User
        fields = ("username",)   # solo usuario; sin email (registro privado)
```

### Vista de registro

```python
# Patrón: si ya autenticado → redirige; GET → form vacío; POST → valida → save → login
def registro(request):
    if request.user.is_authenticated:
        return redirect("reservas:lista")
    if request.method == "POST":
        form = RegistroForm(request.POST)
        if form.is_valid():
            usuario = form.save()
            login(request, usuario)                        # sesión automática
            messages.success(request, "Registro completado. Ya puedes reservar pistas.")
            return redirect("reservas:lista")
    else:
        form = RegistroForm()
    return render(request, "reservas/registro.html", {"form": form})
```

### Protección de vistas

```python
# Aplicar a todas las vistas que requieren sesión activa
@login_required          # → redirige a LOGIN_URL si no hay sesión
def lista_reservas(request): ...

@login_required
def crear_reserva(request): ...

@login_required
def cancelar_reserva(request, pk): ...
```

### ✅ Checklist Fase 3

- [ ] GET `/registro/` → muestra formulario de registro
- [ ] POST `/registro/` con datos válidos → crea usuario, inicia sesión, redirige a `/`
- [ ] POST `/registro/` con contraseñas no coincidentes → muestra errores en form
- [ ] GET `/login/` → muestra formulario de login
- [ ] POST `/login/` con credenciales correctas → redirige a `/`
- [ ] POST `/login/` con credenciales incorrectas → muestra error
- [ ] POST `/logout/` → cierra sesión y redirige a `/login/`
- [ ] GET `/` sin sesión activa → redirige a `/login/`
- [ ] GET `/reservas/nueva/` sin sesión → redirige a `/login/`
- [ ] Usuario autenticado que va a `/registro/` → redirige a `/`

---

## Fase 4 — Formularios y vistas CRUD protegidas

### Objetivo
Implementar las operaciones de creación y cancelación de reservas con validación completa, asignación automática del usuario autenticado y bloqueo de acciones no autorizadas.

### `ReservaForm` — capa anti-corrupción UI→Dominio

```python
class ReservaForm(forms.ModelForm):
    pista = forms.ModelChoiceField(
        queryset=Pista.objects.filter(activa=True),   # solo pistas activas
        label="Pista",
    )

    class Meta:
        model = Reserva
        fields = ("pista", "fecha", "hora_inicio", "hora_fin")
        # usuario NO aparece en el formulario → se asigna desde request.user
        widgets = {
            "fecha":       forms.DateInput(attrs={"type": "date"}),
            "hora_inicio": forms.TimeInput(attrs={"type": "time"}),
            "hora_fin":    forms.TimeInput(attrs={"type": "time"}),
        }

    def clean(self):
        # Delega al modelo la validación de negocio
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
```

### Vista `crear_reserva`

```python
@login_required
def crear_reserva(request):
    if request.method == "POST":
        form = ReservaForm(request.POST)
        if form.is_valid():
            reserva = form.save(commit=False)   # no persiste aún
            reserva.usuario = request.user       # asignación segura
            reserva.full_clean()                 # validación final con usuario
            reserva.save()
            messages.success(request, "Reserva creada correctamente.")
            return redirect("reservas:lista")    # PRG pattern
    else:
        form = ReservaForm()
    return render(request, "reservas/formulario.html", {"form": form})
```

### Vista `cancelar_reserva`

```python
@login_required
def cancelar_reserva(request, pk):
    reserva = get_object_or_404(Reserva, pk=pk)
    if reserva.usuario != request.user:
        raise PermissionDenied("Solo puedes cancelar tus propias reservas.")  # 403
    if request.method == "POST":
        reserva.delete()
        messages.success(request, "Reserva cancelada.")
        return redirect("reservas:lista")
    return render(request, "reservas/cancelar.html", {"reserva": reserva})
```

### Flujo de doble validación

```
Usuario POST /reservas/nueva/
         │
         ▼
   ReservaForm(request.POST)
         │
   form.is_valid()
         │
         ├── ReservaForm.clean()
         │       └── Reserva(temporal).full_clean(exclude=["usuario"])
         │               ├── Guard 1: hora_fin > hora_inicio
         │               └── Guard 2: sin solapamiento
         │
   form.save(commit=False)   ← objeto Reserva en memoria, sin usuario
         │
   reserva.usuario = request.user
         │
   reserva.full_clean()      ← segunda validación con usuario ya asignado
         │
   reserva.save()            ← persiste en BD
```

### ✅ Checklist Fase 4

- [ ] `ReservaForm` no expone el campo `usuario`
- [ ] Solo aparecen pistas con `activa=True` en el desplegable
- [ ] Al crear reserva, `reserva.usuario` = usuario logueado (verificar en admin)
- [ ] Si `hora_fin <= hora_inicio` → error en campo `hora_fin`
- [ ] Si hay solapamiento → error non-field en el formulario
- [ ] Reserva creada aparece en la lista con badge "Tu reserva"
- [ ] Solo el propietario ve el botón "Cancelar" junto a su reserva
- [ ] Si se intenta acceder a `/reservas/<pk>/cancelar/` con otro usuario → 403
- [ ] POST de cancelación elimina la reserva y muestra mensaje flash de éxito
- [ ] Patrón PRG: tras crear/cancelar, el browser está en GET (sin doble-envío con F5)

---

## Fase 5 — Plantillas HTML con Bootstrap 5

### Objetivo
Construir una interfaz limpia, responsive y funcional mediante herencia de plantillas Django, Bootstrap 5 (CDN), mensajes flash y protección CSRF en todos los formularios.

### Jerarquía de plantillas

```
templates/
├── base.html                    ← layout maestro (Bootstrap CDN, navbar, flash)
└── reservas/
    ├── lista.html               ← listado cronológico de reservas
    ├── formulario.html          ← form nueva reserva
    ├── cancelar.html            ← confirmación de cancelación
    ├── login.html               ← form de login
    └── registro.html            ← form de registro
```

### `base.html` — componentes clave

```html
<!doctype html>
<html lang="es">
<head>
    <meta charset="utf-8">
    <meta name="viewport" content="width=device-width, initial-scale=1">
    <title>PadelUrban</title>
    <!-- Bootstrap 5 CDN -->
    <link href="https://cdn.jsdelivr.net/npm/bootstrap@5.3.3/dist/css/bootstrap.min.css" rel="stylesheet">
</head>
<body>
<!-- Navbar con usuario actual y botón logout (via POST + csrf_token) -->
<nav class="navbar navbar-expand-lg navbar-dark bg-primary">
    <div class="container">
        <a class="navbar-brand" href="{% url 'reservas:lista' %}">PadelUrban</a>
        <div class="ms-auto">
            {% if user.is_authenticated %}
                <span class="text-white me-3">{{ user.username }}</span>
                <form method="post" action="{% url 'reservas:logout' %}" class="d-inline">
                    {% csrf_token %}
                    <button class="btn btn-outline-light btn-sm" type="submit">Cerrar sesión</button>
                </form>
            {% else %}
                <a class="btn btn-outline-light btn-sm" href="{% url 'reservas:login' %}">Iniciar sesión</a>
            {% endif %}
        </div>
    </div>
</nav>

<!-- Mensajes flash automáticos -->
<main class="container my-4">
    {% for message in messages %}
        <div class="alert alert-{{ message.tags|default:'info' }}" role="alert">
            {{ message }}
        </div>
    {% endfor %}
    {% block content %}{% endblock %}
</main>
<script src="https://cdn.jsdelivr.net/npm/bootstrap@5.3.3/dist/js/bootstrap.bundle.min.js"></script>
</body>
</html>
```

### Diferenciación visual de reservas propias (`lista.html`)

```html
{% for reserva in reservas %}
<div class="list-group-item {% if reserva.usuario == user %}border-success border-2{% endif %}">
    ...
    {% if reserva.usuario == user %}
        <span class="badge bg-success">Tu reserva</span>
        <a class="btn btn-outline-danger btn-sm" href="{% url 'reservas:cancelar' reserva.pk %}">Cancelar</a>
    {% endif %}
</div>
{% endfor %}
```

> [!NOTE]
> La diferenciación visual usa **borde verde** (`border-success border-2`) y un **badge** "Tu reserva". El botón "Cancelar" solo se renderiza para las reservas propias, añadiendo una capa de UX sobre la protección de servidor ya existente.

### Configuración de directorio de plantillas en `settings.py`

```python
TEMPLATES = [{
    "BACKEND": "django.template.backends.django.DjangoTemplates",
    "DIRS": [BASE_DIR / "templates"],   # ← directorio raíz de plantillas
    "APP_DIRS": True,
    ...
}]
```

### ✅ Checklist Fase 5

- [ ] `base.html` está en `templates/` (no en `templates/reservas/`)
- [ ] Todas las plantillas extienden `base.html` con `{% extends "base.html" %}`
- [ ] Todos los formularios POST tienen `{% csrf_token %}`
- [ ] Navbar muestra `{{ user.username }}` cuando hay sesión activa
- [ ] Navbar muestra "Iniciar sesión" cuando no hay sesión
- [ ] Logout usa formulario POST (no enlace GET)
- [ ] Mensajes flash aparecen correctamente tras crear/cancelar reserva
- [ ] Reservas propias se diferencian visualmente de las ajenas
- [ ] Botón "Cancelar" solo aparece junto a reservas propias
- [ ] Bootstrap 5.3 cargado correctamente (CDN)
- [ ] Diseño responsive (meta viewport presente)

---

## Checklist global de entrega

> [!IMPORTANT]
> Validar **en este orden** antes de la entrega. Cada punto mapea a un criterio de evaluación.

### RF-01 — Control de accesos

- [ ] GET `/` sin login → redirección automática a `/login/`
- [ ] GET `/reservas/nueva/` sin login → redirección a `/login/`
- [ ] GET `/reservas/<pk>/cancelar/` sin login → redirección a `/login/`

### RF-02 — Catálogo de pistas (Admin)

- [ ] `/admin/` accesible con superusuario
- [ ] Al menos **2 pistas** creadas desde el admin
- [ ] `PistaAdmin` muestra columnas: nombre, techada, activa

### RF-03 — Listado de disponibilidad

- [ ] Lista muestra todas las reservas ordenadas por fecha y hora
- [ ] Reservas propias destacadas visualmente (borde verde + badge)
- [ ] Usuario del vecino visible en cada reserva

### RF-04 — Solicitud de reserva

- [ ] Formulario solo pide: Pista, Fecha, Hora inicio, Hora fin
- [ ] `usuario` asignado automáticamente al usuario logueado
- [ ] No es posible reservar en nombre de otro usuario

### RF-05 — Reglas de negocio

- [ ] `hora_fin <= hora_inicio` → error de validación en pantalla
- [ ] Solapamiento → error de validación en pantalla sin crear reserva

### RF-06 — Cancelación segura

- [ ] Iniciar sesión con `vecino2` → no aparece botón Cancelar en reservas de `vecino1`
- [ ] Acceso directo a `/reservas/<pk_de_vecino1>/cancelar/` con `vecino2` → 403

### RT-01 — POO

- [ ] `Pista.__str__()` devuelve el nombre
- [ ] `Reserva.__str__()` devuelve `"{pista} - {fecha} {hora_inicio}-{hora_fin}"`
- [ ] `Reserva.duracion_minutos()` devuelve entero correcto
- [ ] `Reserva.clean()` implementa ambas validaciones

### RT-02 — BBDD relacional

- [ ] `py manage.py migrate` → sin migraciones pendientes
- [ ] FK `pista_id` con `CASCADE` en `reservas_reserva`
- [ ] FK `usuario_id` con `CASCADE` en `reservas_reserva`

### RT-03 — Seguridad

- [ ] `@login_required` en las 3 vistas protegidas
- [ ] `{% csrf_token %}` en todos los formularios POST
- [ ] `PermissionDenied` al cancelar reserva ajena

### RT-04 — Plantillas e interfaz

- [ ] `base.html` como plantilla maestra
- [ ] Bootstrap 5 cargado desde CDN
- [ ] Sistema de mensajes flash operativo
- [ ] Herencia de plantillas: `{% extends "base.html" %}` en todas

---

## Comandos de arranque rápido

```powershell
# Desde la raíz del proyecto, con venv activado:
.\venv\Scripts\Activate.ps1
py manage.py migrate
py manage.py createsuperuser    # solo si no existe ya
py manage.py runserver

# Abrir en el navegador:
# → http://127.0.0.1:8000/          (lista de reservas, requiere login)
# → http://127.0.0.1:8000/admin/    (panel de administración)
# → http://127.0.0.1:8000/registro/ (registro de nuevo vecino)
```

---

## Guía de prompts para Vibe Coding (referencia)

> [!TIP]
> Si necesitas regenerar o modificar alguna parte del código, usa estos prompts como punto de partida en Antigravity:

| Componente | Prompt base |
|---|---|
| Añadir campo a `Pista` | *"En `reservas/models.py`, añade el campo `numero_pistas: int` como IntegerField con default=1 a la clase Pista, crea y aplica la migración"* |
| Filtro por fecha en lista | *"En `lista_reservas` view, añade un parámetro GET `fecha` que filtre el queryset. Actualiza `lista.html` con un input date y botón de búsqueda en Bootstrap 5"* |
| Paginación | *"Añade paginación de 10 elementos a `lista_reservas` usando `Paginator` de Django. Actualiza `lista.html` con controles de paginación Bootstrap"* |
| Tests unitarios | *"Escribe tests en `reservas/tests.py` para: (1) `Reserva.clean()` con solapamiento, (2) `Reserva.clean()` con hora_fin <= hora_inicio, (3) vista cancelar_reserva con usuario no propietario devuelve 403"* |
