# DESIGN.md — Documento de Arquitectura Técnica
## PadelUrban · Sistema de Reserva de Pistas de Pádel

> **Versión:** 1.0  
> **Fecha:** 2026-11-27  
> **Autor:** Arquitecto de Software Senior  
> **Proyecto:** Residencial Las Palas — PEC E2 (UF2405)

---

## 1. Visión General

PadelUrban es una aplicación web **monolítica** construida sobre el patrón **MVT** (Model–View–Template) de Django. Su responsabilidad única es gestionar el ciclo de vida completo de una reserva de pista de pádel dentro de una comunidad de propietarios cerrada.

### 1.1 Principios de diseño aplicados

| Principio | Aplicación concreta |
|---|---|
| **Single Responsibility** | Cada módulo (`models`, `views`, `forms`) tiene una única razón de cambio |
| **Open/Closed** | Validaciones encapsuladas en `clean()` del modelo; extendibles sin tocar vistas |
| **DRY** | Plantilla base (`base.html`) heredada por todas las vistas; lógica de solapamiento en un solo lugar |
| **Defense in Depth** | Validación doble: en `ModelForm.clean()` y en `Model.full_clean()` antes del `save()` |
| **Least Privilege** | Ninguna vista expone datos ni acciones sin `@login_required`; el borrado comprueba propiedad explícitamente |

---

## 2. Arquitectura del Sistema

### 2.1 Stack tecnológico

```
┌─────────────────────────────────────────────────────────┐
│                     CLIENTE (Browser)                   │
│              Bootstrap 5.3 · HTML5 · CSS3               │
└──────────────────────────┬──────────────────────────────┘
                           │ HTTP/HTTPS
┌──────────────────────────▼──────────────────────────────┐
│                 CAPA DE PRESENTACIÓN                     │
│           Django Template Engine (Jinja-like)           │
│  base.html · lista.html · formulario.html · cancelar.html│
│       login.html · registro.html                        │
└──────────────────────────┬──────────────────────────────┘
                           │ context dict
┌──────────────────────────▼──────────────────────────────┐
│                   CAPA DE APLICACIÓN                     │
│              Django Views + Forms (MVT)                 │
│  LoginViewPersonalizada · registro · lista_reservas      │
│  crear_reserva · cancelar_reserva                       │
│  RegistroForm · ReservaForm                             │
└──────────────────────────┬──────────────────────────────┘
                           │ ORM queries
┌──────────────────────────▼──────────────────────────────┐
│                    CAPA DE DOMINIO                       │
│               Django Models (ORM + POO)                 │
│           Pista · Reserva · User (built-in)             │
└──────────────────────────┬──────────────────────────────┘
                           │ SQL
┌──────────────────────────▼──────────────────────────────┐
│                  CAPA DE PERSISTENCIA                    │
│                   SQLite3 · db.sqlite3                   │
└─────────────────────────────────────────────────────────┘
```

### 2.2 Estructura de directorios

```
ResidencialPalas/               ← raíz del proyecto
│
├── padelurban/                 ← paquete de configuración del proyecto Django
│   ├── settings.py             ← configuración global (BD, apps, auth, i18n)
│   ├── urls.py                 ← enrutador raíz → delega a reservas.urls
│   ├── wsgi.py
│   └── asgi.py
│
├── reservas/                   ← aplicación Django principal (único bounded context)
│   ├── models.py               ← Pista, Reserva (dominio + validaciones)
│   ├── forms.py                ← RegistroForm, ReservaForm (capa anti-corrupción UI→Dominio)
│   ├── views.py                ← controladores HTTP (CBV + FBV)
│   ├── urls.py                 ← tabla de rutas de la app (namespace: "reservas")
│   ├── admin.py                ← back-office PistaAdmin, ReservaAdmin
│   ├── migrations/             ← historial de esquema de BD
│   │   └── 0001_initial.py
│   └── tests.py
│
├── templates/                  ← raíz de plantillas (configurada en DIRS)
│   ├── base.html               ← layout maestro: navbar, mensajes flash, Bootstrap CDN
│   └── reservas/               ← plantillas de la app (namespaced)
│       ├── lista.html
│       ├── formulario.html
│       ├── cancelar.html
│       ├── login.html
│       └── registro.html
│
├── manage.py
├── requirements.txt            ← Django>=5.0,<6.0
├── db.sqlite3                  ← base de datos (excluida de git en producción)
├── .gitignore
├── README.md
├── requisitos.md               ← enunciado PEC E2
├── DESIGN.md                   ← este documento
└── PLAN.md                     ← hoja de ruta de desarrollo por fases
```

---

## 3. Modelo de Dominio

### 3.1 Diagrama Entidad-Relación (Crow's Foot / Patas de Gallo)

```mermaid
erDiagram
    AUTH_USER {
        int id PK "BigAutoField · autoincremental"
        varchar username "max 150 · UNIQUE · NOT NULL"
        varchar password "hash Django · NOT NULL"
        bool is_staff "acceso a /admin/ · default False"
        bool is_active "cuenta habilitada · default True"
        datetime date_joined "fecha de alta automática"
    }

    RESERVAS_PISTA {
        int id PK "BigAutoField · autoincremental"
        varchar nombre "max 100 · NOT NULL"
        bool techada "default False · NOT NULL"
        bool activa "default True · NOT NULL"
    }

    RESERVAS_RESERVA {
        int id PK "BigAutoField · autoincremental"
        int pista_id FK "→ RESERVAS_PISTA.id · CASCADE"
        int usuario_id FK "→ AUTH_USER.id · CASCADE"
        date fecha "NOT NULL"
        time hora_inicio "NOT NULL"
        time hora_fin "NOT NULL"
    }

    RESERVAS_PISTA  ||--o{ RESERVAS_RESERVA : "puede tener"
    AUTH_USER       ||--o{ RESERVAS_RESERVA : "realiza"
```

#### Lectura de la notación Patas de Gallo

| Símbolo | Significado | Lectura en este diagrama |
|---|---|---|
| `\|\|` (dos barras) | **Uno** exactamente — lado obligatorio | Una `PISTA` tiene **exactamente uno** como propietario de cada reserva |
| `o{` (círculo + pata de gallo) | **Cero o muchos** — lado opcional múltiple | Una `PISTA` puede tener **cero o muchas** `RESERVA` |
| `\|\|` ← `AUTH_USER` | Cardinalidad mínima 1, máxima 1 | Cada `RESERVA` pertenece a **exactamente un** `USER` |
| `o{` ← `RESERVAS_RESERVA` | Cardinalidad mínima 0, máxima N | Un `USER` puede tener **ninguna o muchas** `RESERVA` |

```
AUTH_USER          RESERVAS_RESERVA
    ||  ————————————————  o{
   uno                   cero o muchos
   (obligatorio)         (opcional)

RESERVAS_PISTA     RESERVAS_RESERVA
    ||  ————————————————  o{
   uno                   cero o muchos
   (obligatorio)         (opcional)
```

### 3.2 Especificación detallada de modelos

#### `Pista`

| Campo | Tipo Django | Tipo Python | Restricciones | Valor por defecto |
|---|---|---|---|---|
| `id` | `BigAutoField` | `int` | PK, autoincremental | — |
| `nombre` | `CharField(100)` | `str` | NOT NULL, max 100 chars | — |
| `techada` | `BooleanField` | `bool` | NOT NULL | `False` |
| `activa` | `BooleanField` | `bool` | NOT NULL | `True` |

**Comportamiento de clase:**
- `Meta.ordering = ["nombre"]` → queries sin `order_by` devuelven pistas en orden alfabético
- `__str__()` → devuelve `self.nombre` para representación legible en admin y templates

#### `Reserva`

| Campo | Tipo Django | Tipo Python | Restricciones | Valor por defecto |
|---|---|---|---|---|
| `id` | `BigAutoField` | `int` | PK, autoincremental | — |
| `pista` | `ForeignKey(Pista)` | `Pista` | NOT NULL, CASCADE | — |
| `usuario` | `ForeignKey(User)` | `User` | NOT NULL, CASCADE | — |
| `fecha` | `DateField` | `date` | NOT NULL | — |
| `hora_inicio` | `TimeField` | `time` | NOT NULL | — |
| `hora_fin` | `TimeField` | `time` | NOT NULL | — |

**Comportamiento de clase:**
- `Meta.ordering = ["fecha", "hora_inicio", "pista__nombre"]` → listado cronológico natural
- `__str__()` → `"{pista} - {fecha} {hora_inicio}-{hora_fin}"`
- `duracion_minutos()` → calcula duración en minutos: `(hora_fin - hora_inicio)` en entero
- `clean()` → **motor de reglas de negocio** (ver sección 3.3)

### 3.3 Reglas de negocio — `Reserva.clean()`

```
clean() ejecuta dos guards en orden:

Guard 1 — Integridad temporal
─────────────────────────────
IF hora_fin <= hora_inicio
    RAISE ValidationError(campo="hora_fin")

Guard 2 — Anti-solapamiento
────────────────────────────
IF pista AND fecha AND hora_inicio AND hora_fin:
    candidatos = Reserva.objects.filter(
        pista=self.pista,
        fecha=self.fecha,
        hora_inicio__lt=self.hora_fin,   ← empieza antes de que yo acabe
        hora_fin__gt=self.hora_inicio    ← acaba después de que yo empiece
    ).exclude(pk=self.pk)               ← excluir edición propia

    IF candidatos.exists()
        RAISE ValidationError(non_field)
```

> [!IMPORTANT]
> La validación se invoca desde dos puntos:
> 1. `ReservaForm.clean()` → validación **antes** de asignar `usuario` (formulario web)
> 2. `crear_reserva` view → `reserva.full_clean()` **después** de asignar `request.user` al objeto

### 3.4 Invariantes del sistema

1. **Una pista no puede tener dos reservas solapadas el mismo día.** (RF-05)
2. **`hora_fin` siempre es posterior a `hora_inicio`.** (RF-05)
3. **El campo `usuario` de una reserva siempre es el usuario autenticado en el momento de creación.** (RF-04)
4. **Solo el propietario de una reserva puede eliminarla.** (RF-06)
5. **Solo se pueden reservar pistas con `activa=True`.** (ReservaForm queryset filtrado)

---

## 4. Mapa de URLs y flujo de navegación

### 4.1 Tabla de rutas

| Patrón URL | Nombre (namespace) | Vista | Método | Auth requerida |
|---|---|---|---|---|
| `/admin/` | — | Django Admin | GET/POST | Staff (`is_staff`) |
| `/` | `reservas:lista` | `lista_reservas` | GET | ✅ Sí |
| `/reservas/` | `reservas:lista_reservas` | `lista_reservas` | GET | ✅ Sí |
| `/reservas/nueva/` | `reservas:crear` | `crear_reserva` | GET / POST | ✅ Sí |
| `/reservas/<pk>/cancelar/` | `reservas:cancelar` | `cancelar_reserva` | GET / POST | ✅ Sí + propietario |
| `/registro/` | `reservas:registro` | `registro` | GET / POST | ❌ No (anónimo) |
| `/login/` | `reservas:login` | `LoginViewPersonalizada` | GET / POST | ❌ No (anónimo) |
| `/logout/` | `reservas:logout` | `LogoutView` (built-in) | POST | ✅ Sí |

### 4.2 Diagrama de flujo de navegación

```mermaid
flowchart TD
    A([Usuario anónimo]) --> B[GET cualquier URL protegida]
    B --> C[Redirige a /login/]
    C --> D{¿Credenciales válidas?}
    D -- No --> C
    D -- Sí --> E[GET / → lista_reservas]

    E --> F[Nueva reserva]
    F --> G[GET /reservas/nueva/]
    G --> H{¿Formulario válido?}
    H -- Errores --> G
    H -- OK --> I[POST: save + flash success]
    I --> E

    E --> J[Cancelar reserva propia]
    J --> K[GET /reservas/pk/cancelar/]
    K --> L{¿Es propietario?}
    L -- No --> M[403 PermissionDenied]
    L -- Sí --> N{¿Confirma POST?}
    N -- No --> E
    N -- Sí --> O[DELETE + flash success]
    O --> E

    E --> P[POST /logout/]
    P --> C

    A --> Q[GET /registro/]
    Q --> R{¿Formulario válido?}
    R -- Errores --> Q
    R -- OK --> S[Crea usuario + login automático]
    S --> E
```

---

## 5. Capa de Formularios

### 5.1 `RegistroForm` (hereda `UserCreationForm`)

| Campo expuesto | Validación automática |
|---|---|
| `username` | Unicidad en BD, longitud, caracteres permitidos |
| `password1` | Validadores de Django (`AUTH_PASSWORD_VALIDATORS`) |
| `password2` | Coincidencia con `password1` |

> [!NOTE]
> `email` está deliberadamente excluido de `fields` para mantener el registro mínimo (solo vecinos de la comunidad, no registro público).

### 5.2 `ReservaForm` (hereda `ModelForm`)

| Campo | Widget | Restricción adicional |
|---|---|---|
| `pista` | `Select` (ModelChoiceField) | Queryset filtrado: solo `activa=True` |
| `fecha` | `DateInput(type="date")` | Selector nativo del browser |
| `hora_inicio` | `TimeInput(type="time")` | Selector nativo del browser |
| `hora_fin` | `TimeInput(type="time")` | Selector nativo del browser |

**Flujo de validación del formulario:**
```
ReservaForm.clean()
  └─→ instancia Reserva temporal (usuario=None)
  └─→ llama instancia.full_clean(exclude=["usuario"])
       ├─→ Reserva.clean() → Guard 1 + Guard 2
       └─→ Si ValidationError → re-raise como forms.ValidationError
```

---

## 6. Capa de Vistas

### 6.1 Resumen de vistas

```mermaid
classDiagram
    class LoginViewPersonalizada {
        +template_name: str
        +redirect_authenticated_user: bool
    }
    class registro {
        <<function view>>
        +GET: render RegistroForm vacío
        +POST: validar → save → login → redirect lista
    }
    class lista_reservas {
        <<function view>>
        +decorador: login_required
        +GET: Reserva.objects.select_related().all()
    }
    class crear_reserva {
        <<function view>>
        +decorador: login_required
        +GET: render ReservaForm vacío
        +POST: validar → asignar usuario → full_clean → save
    }
    class cancelar_reserva {
        <<function view>>
        +decorador: login_required
        +GET: render confirmación
        +POST: comprobar propietario → delete → redirect
    }
```

### 6.2 Patrón PRG (Post/Redirect/Get)

Todas las vistas con formulario POST implementan el patrón **PRG** para evitar reenvíos accidentales del formulario:

```
POST /reservas/nueva/  →  (si válido)  →  302 redirect  →  GET /
POST /reservas/pk/cancelar/  →  302 redirect  →  GET /
```

---

## 7. Capa de Plantillas

### 7.1 Jerarquía de herencia

```
base.html                   ← layout maestro
│  ├── navbar (Bootstrap)
│  ├── mensajes flash
│  └── {% block content %}
│
├── reservas/lista.html
├── reservas/formulario.html
├── reservas/cancelar.html
├── reservas/login.html
└── reservas/registro.html
```

### 7.2 Variables de contexto por plantilla

| Plantilla | Variables | Fuente |
|---|---|---|
| `lista.html` | `reservas` (QuerySet) | `lista_reservas` view |
| `formulario.html` | `form` (ReservaForm) | `crear_reserva` view |
| `cancelar.html` | `reserva` (Reserva) | `cancelar_reserva` view |
| `login.html` | `form` (AuthenticationForm) | `LoginViewPersonalizada` |
| `registro.html` | `form` (RegistroForm) | `registro` view |
| Todas | `user`, `messages` | Context processors globales |

---

## 8. Sistema de Autenticación e Identidad de Vecinos

Esta sección documenta todas las decisiones de diseño relativas al ciclo de vida de la identidad de un vecino: registro, inicio de sesión, almacenamiento seguro de credenciales y gestión del cambio de contraseña.

---

### 8.1 Formulario de registro

El formulario de registro está implementado en [`reservas/forms.py`](reservas/forms.py) mediante `RegistroForm`, que hereda de `UserCreationForm` del sistema de autenticación integrado de Django.

#### Campos expuestos al vecino

| Campo | Tipo HTML | Obligatorio | Validaciones automáticas |
|---|---|---|---|
| `username` (nombre de usuario) | `text` | ✅ | Único en BD · máx. 150 chars · solo letras, números y `@/./+/-/_` |
| `password1` (contraseña) | `password` | ✅ | Mín. 8 chars · no solo numérica · no demasiado común · no similar al username |
| `password2` (confirmar contraseña) | `password` | ✅ | Debe coincidir exactamente con `password1` |

#### ¿Por qué no pedimos email?

```python
class RegistroForm(UserCreationForm):
    class Meta(UserCreationForm.Meta):
        model = User
        fields = ("username",)   # ← email deliberadamente excluido
```

El email está excluido por decisión de diseño consciente:

1. **Contexto cerrado:** PadelUrban es una aplicación privada para una comunidad de propietarios. No es un registro público en internet — los vecinos son un grupo conocido y acotado.
2. **Privacidad:** Recoger emails implica responsabilidades RGPD (Reglamento General de Protección de Datos) adicionales — consentimiento explícito, política de privacidad, derecho al olvido. Al no recogerlos, se elimina ese riesgo.
3. **Coherencia con el modelo de reset:** Como se explica en la sección 8.3, el reset de contraseña por email está deliberadamente desactivado. Recoger un campo que nunca se usa generaría confusión en el usuario y datos innecesarios en la BD.

#### Flujo de registro completo

```mermaid
flowchart TD
    A([Vecino accede a /registro/]) --> B{¿Ya tiene sesión?}
    B -- Sí --> C[Redirige a / lista de reservas]
    B -- No --> D[Muestra RegistroForm vacío]
    D --> E[Vecino rellena username + password1 + password2]
    E --> F{form.is_valid?}
    F -- No --> G[Muestra errores en el formulario]
    G --> E
    F -- Sí --> H[form.save → User creado en BD]
    H --> I["password hasheada con PBKDF2+SHA-256"]
    I --> J[login automático con el nuevo usuario]
    J --> K[messages.success flash]
    K --> C
```

---

### 8.2 Almacenamiento seguro de contraseñas

> [!IMPORTANT]
> Las contraseñas **nunca se almacenan en texto plano** en ningún punto del sistema. Django aplica hashing unidireccional con sal aleatoria antes de cualquier escritura en la base de datos.

#### Algoritmo: PBKDF2 + SHA-256

Django utiliza **PBKDF2** (*Password-Based Key Derivation Function 2*) con la función hash **SHA-256** como algoritmo predeterminado. Es el estándar recomendado por NIST (SP 800-132).

```
Contraseña en claro
        │
        ▼
  PBKDF2(
    password  = "contraseña_del_vecino",
    salt      = bytes_aleatorios_únicos_por_usuario,   ← generado en cada registro
    iterations= 870.000,                               ← Django 5 por defecto
    hash_func = SHA-256
  )
        │
        ▼
  Hash resultante en Base64
```

#### Formato almacenado en `auth_user.password`

Lo que se guarda en la columna `password` de SQLite tiene **cuatro segmentos** separados por `$`:

```
pbkdf2_sha256 $ 870000 $ aBcDeFgHiJ1234 $ kL5mN8oP2qR7sT0uV3wX6yZ9aB==
      │              │           │                        │
  algoritmo    iteraciones   sal (22 chars        hash en Base64
                              Base64 aleatorio)   (43 chars)
```

#### Verificación en el login (sin descifrar)

```
Login: vecino introduce su contraseña
              │
              ▼
        Django extrae la sal de la BD (el tercer segmento)
              │
              ▼
        Repite PBKDF2(contraseña_introducida, sal_guardada, 870.000, SHA-256)
              │
              ▼
        Compara resultado con el hash almacenado
              │
        ┌─────┴─────┐
       Igual       Distinto
        │               │
      Acceso         Acceso
     concedido      denegado
```

> El hash es **unidireccional**: matemáticamente no es reversible. Aunque alguien accediera a la base de datos y leyera el campo `password`, no podría recuperar la contraseña original.

#### Validadores de contraseña activos

Configurados en [`padelurban/settings.py`](padelurban/settings.py):

| Validador | Regla que impone |
|---|---|
| `UserAttributeSimilarityValidator` | La contraseña no puede parecerse al nombre de usuario |
| `MinimumLengthValidator` | Mínimo 8 caracteres |
| `CommonPasswordValidator` | No puede ser una contraseña de la lista de las 20.000 más comunes (`password`, `123456789`…) |
| `NumericPasswordValidator` | No puede ser enteramente numérica |

---

### 8.3 Reset de contraseña — Decisión de NO implementarlo

> [!CAUTION]
> El reset de contraseña por email está **deliberadamente desactivado** en PadelUrban. Esta es una decisión de seguridad, no una omisión.

#### El problema: suplantación sin verificación de identidad

Un sistema de reset de contraseña funciona así en su forma más básica:

```
Atacante conoce el username de "vecino1"
            │
            ▼
Rellena el formulario de reset con ese username
            │
            ▼
Sistema envía enlace de reset... ¿a qué email?
            │
      ┌─────┴──────────────────┐
   Sin email              Con email registrado
   en la BD                    │
      │                   Enlace enviado al email real
   Error o enlace              │
   enviado a nadie        Solo el propietario del email puede resetear
```

**En PadelUrban el email no está registrado.** Si se implementara un reset sin email, cualquier persona que conozca el `username` de otro vecino podría:

1. Ir a `/password-reset/`
2. Introducir el username ajeno
3. El sistema no tiene forma de verificar si quien pide el reset es el propietario de la cuenta
4. La contraseña del vecino quedaría inutilizada o tomada por el atacante

Esto convertiría el reset en un vector de **denegación de servicio** (bloquear el acceso de un vecino) o de **toma de cuenta** si el nuevo password se comunica al atacante de algún modo.

#### Decisión de diseño formal (ADR)

| Aspecto | Detalle |
|---|---|
| **Funcionalidad desactivada** | `PasswordResetView`, `PasswordResetConfirmView` y URLs asociadas |
| **Motivo principal** | No existe email registrado → imposible verificar la identidad del solicitante |
| **Riesgo evitado** | Toma de cuenta o denegación de servicio por parte de cualquier vecino que conozca un username |
| **Alternativa para administrador** | El superusuario puede cambiar la contraseña de cualquier vecino desde `/admin/auth/user/<id>/password/` |
| **Condición para habilitarlo en el futuro** | Añadir campo `email` al registro + validación de unicidad + proceso de confirmación de email |

---

### 8.4 Cambio de contraseña para el usuario autenticado

A diferencia del reset, el **cambio de contraseña estando logueado es seguro** porque la identidad del solicitante ya está verificada por la propia sesión activa de Django.

#### ¿Por qué es seguro en este caso?

```
Vecino autenticado (sesión activa en servidor)
            │
            ▼
Solicita cambio de contraseña
            │
            ▼
Sistema pide la CONTRASEÑA ACTUAL
            │
        ¿Es correcta?
        ┌───┴───┐
       No      Sí
        │       │
     Deniega   Permite establecer nueva contraseña
     el cambio con validadores activos
```

La contraseña actual actúa como **segundo factor de verificación**: solo el vecino que realmente conoce su contraseña puede cambiarla. Un atacante que haya tomado un equipo desbloqueado no puede cambiar la contraseña sin saber la anterior.

#### Implementación con Django built-in

Django incluye `PasswordChangeView` lista para usar. Para activarla habría que añadir a [`reservas/urls.py`](reservas/urls.py):

```python
from django.contrib.auth import views as auth_views

path(
    "cambiar-contrasena/",
    auth_views.PasswordChangeView.as_view(
        template_name="reservas/cambiar_contrasena.html",
        success_url="/cambiar-contrasena/hecho/",
    ),
    name="password_change",
),
path(
    "cambiar-contrasena/hecho/",
    auth_views.PasswordChangeDoneView.as_view(
        template_name="reservas/cambiar_contrasena_hecho.html",
    ),
    name="password_change_done",
),
```

> [!NOTE]
> `PasswordChangeView` aplica `@login_required` internamente. Si un usuario anónimo intenta acceder a `/cambiar-contrasena/`, Django lo redirige automáticamente a `/login/`.

#### Resumen de la política de gestión de contraseñas

| Acción | Disponible | Requiere | Motivo |
|---|---|---|---|
| Establecer contraseña (registro) | ✅ | Ninguno (formulario público) | Primera creación de identidad |
| Iniciar sesión | ✅ | Username + contraseña correcta | Verificación de identidad |
| Cambiar contraseña (logueado) | ✅ *(a implementar en URL)* | Sesión activa + contraseña actual | Identidad doblemente verificada |
| Reset sin email (anónimo) | ❌ | — | Sin verificación de identidad posible |
| Reset por email | ❌ *(pendiente de email en BD)* | Email registrado y confirmado | Requiere añadir campo email al modelo |
| Cambio por administrador | ✅ | Acceso a `/admin/` con `is_staff` | Gestión administrativa manual |

---

## 9. Seguridad

### 8.1 Mecanismos de protección implementados

| Vector de ataque | Mecanismo de defensa | Dónde |
|---|---|---|
| Acceso no autenticado | `@login_required` + `LOGIN_URL` | `views.py` + `settings.py` |
| CSRF | `{% csrf_token %}` en todos los forms POST | Todas las plantillas con form |
| Escalada de privilegios (borrar reserva ajena) | Comparación explícita `reserva.usuario != request.user` → `PermissionDenied` | `cancelar_reserva` view |
| Inyección SQL | Django ORM (queries parametrizadas) | Todo el acceso a BD |
| Clickjacking | `XFrameOptionsMiddleware` | `settings.py` MIDDLEWARE |
| Contraseñas débiles | `AUTH_PASSWORD_VALIDATORS` (4 validators) | `settings.py` |
| Reserva en nombre de otro | Campo `usuario` nunca expuesto en form; asignado desde `request.user` | `crear_reserva` view |

### 8.2 Configuración de redirecciones de autenticación

```python
LOGIN_URL            = "login"           # → /login/   (redirige anónimos)
LOGIN_REDIRECT_URL   = "reservas:lista"  # → /         (tras login exitoso)
LOGOUT_REDIRECT_URL  = "login"           # → /login/   (tras logout)
```

---

## 9. Base de Datos

### 9.1 Esquema SQLite3

```sql
-- Tabla generada por Django Auth (simplificada)
CREATE TABLE auth_user (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    username    VARCHAR(150) NOT NULL UNIQUE,
    password    VARCHAR(128) NOT NULL,
    is_staff    BOOL NOT NULL,
    is_active   BOOL NOT NULL
    -- ... otros campos Django
);

-- Tabla Pista
CREATE TABLE reservas_pista (
    id      INTEGER PRIMARY KEY AUTOINCREMENT,
    nombre  VARCHAR(100) NOT NULL,
    techada BOOL NOT NULL,
    activa  BOOL NOT NULL
);

-- Tabla Reserva
CREATE TABLE reservas_reserva (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    pista_id    INTEGER NOT NULL REFERENCES reservas_pista(id) ON DELETE CASCADE,
    usuario_id  INTEGER NOT NULL REFERENCES auth_user(id) ON DELETE CASCADE,
    fecha       DATE NOT NULL,
    hora_inicio TIME NOT NULL,
    hora_fin    TIME NOT NULL
);
```

### 9.2 Índices implícitos de Django ORM

Django crea automáticamente índices en todas las columnas `ForeignKey`:
- `reservas_reserva.pista_id`
- `reservas_reserva.usuario_id`

> [!TIP]
> Para producción real, se añadiría un índice compuesto `(pista_id, fecha)` para acelerar la consulta de solapamiento, que es la más frecuente y crítica.

---

## 10. Decisiones de arquitectura (ADRs)

### ADR-01: Validación en modelo, no solo en formulario

**Decisión:** La lógica anti-solapamiento vive en `Reserva.clean()`, no en `ReservaForm.clean()`.  
**Razón:** El modelo es la única fuente de verdad del dominio. Si en el futuro se expone una API REST o se usa el admin de Django, las reglas se aplican igualmente sin duplicar código.  
**Consecuencia:** `ReservaForm.clean()` actúa como adaptador que delega a `full_clean()`.

### ADR-02: Vistas funcionales sobre CBV para CRUD simple

**Decisión:** `lista_reservas`, `crear_reserva` y `cancelar_reserva` son FBV (Function-Based Views).  
**Razón:** La lógica de negocio adicional (asignar `request.user`, comprobar propiedad) hace las CBV genéricas más complejas de sobreescribir que de escribir directamente.  
**Excepción:** `LoginViewPersonalizada` hereda de `LoginView` CBV porque no añade lógica extra, solo cambia el template.

### ADR-04: Sin reset de contraseña por email; cambio solo con sesión activa

**Decisión:** No se implementa `PasswordResetView` (reset anónimo). Sí se prevé `PasswordChangeView` (cambio autenticado).  
**Razón:** El formulario de registro no recoge email. Sin email verificado, el sistema no tiene forma de acreditar que quien pide el reset es el propietario de la cuenta. Cualquier vecino que conozca el `username` de otro podría solicitar un reset, provocando denegación de acceso o toma de cuenta. El cambio con sesión activa es seguro porque la identidad ya está verificada por Django y se exige la contraseña actual como segundo factor.  
**Consecuencia:** Si un vecino pierde su contraseña, el administrador la restablece desde `/admin/`. Para habilitar el reset en el futuro se debe añadir el campo `email` al registro con validación de unicidad y confirmación de dirección.

### ADR-03: SQLite3 como motor de BD

**Decisión:** Se usa SQLite3 en lugar de PostgreSQL.  
**Razón:** Entorno de curso, instalación cero, suficiente para carga de una comunidad de vecinos.  
**Consecuencia conocida:** No soporta escrituras concurrentes en alta carga. Migración a PostgreSQL requeriría solo cambiar `DATABASES` en `settings.py` sin tocar el código de aplicación.

---

## 11. Limitaciones conocidas y deuda técnica

| ID | Descripción | Impacto | Solución futura |
|---|---|---|---|
| LT-01 | `SECRET_KEY` hardcodeada en `settings.py` | Crítico en producción | Variable de entorno (`python-decouple` o `.env`) |
| LT-02 | `DEBUG=True` y `ALLOWED_HOSTS=[]` | Crítico en producción | Separar `settings_dev.py` / `settings_prod.py` |
| LT-03 | Sin paginación en lista de reservas | UX degradada con >50 reservas | `Paginator` de Django |
| LT-04 | Sin filtro por fecha en listado | UX básica | Formulario de filtro o `django-filter` |
| LT-05 | Sin tests unitarios implementados | Riesgo de regresión | Tests en `tests.py` para `clean()` y vistas |
| LT-06 | Sin índice compuesto `(pista_id, fecha)` | Performance en BD grande | `Meta.indexes` en `Reserva` |
