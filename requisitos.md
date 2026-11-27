# Prueba de Evaluación Continua E2

## UF2405

**Modelo de programación web y bases de datos**

**MF0227_3 Programación orientada a objetos**

(IFCD0112 Programación con lenguajes orientados a objetos y bases de datos relacionales)

**Código del curso:** 149_L1SFC2400153_3613

**Apellidos del alumno/a:**

**Nombre del alumno/a:**

**Fecha:**

**Profesor:** Pedro Garcia Gil

**Nota UF2405:**

## Caso práctico

### Sistema Web de Reserva de Pistas de Pádel (PadelUrban)

#### Enunciado y contexto

La comunidad de propietarios del "Residencial Las Palas" requiere digitalizar el control de accesos y la gestión de reservas de sus pistas de pádel. Hasta la fecha, las reservas se anotaban en papel físico en conserjería, provocando quejas continuas por tachones, falta de control en los horarios y solapamiento de partidos.

Como desarrollador/a web, debes construir la aplicación web PadelUrban utilizando el framework Django (Python) con base de datos relacional SQLite3, aplicando principios de Programación Orientada a Objetos (POO), arquitectura MVT y control estricto de accesos.

## 1. Requisitos funcionales (RF)

- **RF-01: Control de accesos y seguridad:** Los vecinos deben poder registrarse mediante formulario web (usuario y contraseña) e iniciar/cerrar sesión. Ningún usuario anónimo (sin sesión activa) podrá acceder al listado de reservas ni solicitar pistas; será redirigido al login.
- **RF-02: Catálogo de pistas:** Existirá un modelo `Pista` (nombre, techada: sí/no, activa: sí/no) gestionable inicialmente desde el panel de administración de Django (`/admin`).
- **RF-03: Listado de disponibilidad:** La página principal para usuarios autenticados mostrará las reservas cronológicas, diferenciando visualmente las que pertenecen al usuario conectado.
- **RF-04: Solicitud de reserva con asignación automática:** El formulario de reserva solicitará únicamente: Pista, Fecha, Hora de inicio y Hora de fin. El sistema vinculará la reserva automáticamente al usuario autenticado (`request.user`), impidiendo que se reserve en nombre de terceros.
- **RF-05: Reglas de negocio en POO (Validaciones):** En el método `clean()` del modelo `Reserva` se validará:
  1. Hora de fin posterior a la hora de inicio.
  2. No solapamiento: la pista no puede estar ocupada en ese mismo día y tramo horario.
- **RF-06: Cancelación segura:** Un vecino únicamente podrá eliminar o cancelar sus propias reservas. Si intenta cancelar la reserva de otro propietario, el sistema bloqueará la acción.

## 2. Requisitos técnicos y de arquitectura (RT)

- **RT-01 (POO en Django):** Modelos `Pista` y `Reserva` en `models.py` con atributos tipados, método `__str__`, método de validación `clean()` y método de cálculo de instancia `duracion_minutos()`.
- **RT-02 (BBDD relacional):** Uso de SQLite3 con claves foráneas (`ForeignKey`) e integridad referencial `on_delete=models.CASCADE`.
- **RT-03 (Seguridad y vistas):** Protección de vistas mediante el decorador `@login_required`, formularios `ModelForm` y protección contra ataques CSRF (`{% csrf_token %}`).
- **RT-04 (Plantillas y UI):** Arquitectura MVT con plantilla base (`base.html`), Bootstrap 5 (CDN) y sistema de mensajes flash.

## Guía de trabajo con Google Antigravity (Vibe Coding)

Utiliza el asistente de IA en Antigravity para acelerar la construcción de la aplicación siguiendo una interacción iterativa por fases. Recuerda que debes comprender y validar cada fragmento de código antes de incorporarlo.

- **Fase 1:** Preparación del entorno y proyecto Django.
- **Fase 2:** Modelado de datos y POO (`models.py`).
- **Fase 3:** Control de accesos y autenticación.
- **Fase 4:** Formularios y vistas CRUD protegidas.
- **Fase 5:** Plantillas HTML con Bootstrap 5.

## Criterios de evaluación y calificación (10 puntos)

| Criterio | Puntuación | Aspectos evaluados |
|---|---:|---|
| Modelos y POO | 2.5 puntos | Clases bien estructuradas, herencia, ForeignKey, `__str__`, cálculo de duración y validación anti-solapamiento en `clean()`. |
| Control de accesos | 2.5 puntos | Registro seguro de vecinos, login/logout operativos, `@login_required` y redirección de usuarios no autenticados. |
| Lógica de reservas | 2.0 puntos | Asignación automática de `request.user`, tratamiento de errores y bloqueo de borrado a usuarios no propietarios. |
| Plantillas e interfaz (MVT) | 1.5 puntos | Herencia de plantillas (`base.html`), maquetación limpia en Bootstrap 5, mensajes flash y token CSRF. |
| Vibe Coding y defensa | 1.5 puntos | Explicación solvente del código generado en Antigravity y justificación técnica en la defensa individual (3 min). |

## Lista de verificación previa a la entrega

- [x] Acceso anónimo bloqueado: si entro sin login a `/reservas/`, el sistema me redirige automáticamente a `/login/`.
- [x] Registro funcional: puedo crear un nuevo vecino (por ejemplo, `vecino1`) e iniciar sesión correctamente.
- [x] Asignación automática: al crear una reserva, se asocia directamente a mi usuario sin seleccionarlo en el formulario.
- [x] Validación de solapamiento: no permite reservar la misma pista a la misma hora y muestra error en pantalla.
- [x] Validación horaria: no permite que la hora de fin sea anterior a la hora de inicio.
- [x] Privacidad en borrado: si inicio sesión con otro usuario, no puedo cancelar las reservas ajenas.
- [x] BBDD y superusuario: las migraciones están pasadas en SQLite3 y el admin dispone de al menos 2 pistas creadas.
