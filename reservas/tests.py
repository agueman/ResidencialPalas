from datetime import date, time

from django.contrib.auth.models import User
from django.core.exceptions import ValidationError
from django.test import TestCase
from django.urls import reverse

from .models import Pista, Reserva


# ─────────────────────────────────────────────────────────────────────────────
# TESTS DE REGISTRO DE USUARIO
# ─────────────────────────────────────────────────────────────────────────────

class RegistroViewTests(TestCase):
    """Verifica el formulario de alta de nuevos vecinos."""

    def test_get_muestra_formulario(self):
        """GET /registro/ devuelve 200 y renderiza el formulario vacío."""
        response = self.client.get(reverse("reservas:registro"))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "<form")

    def test_registro_crea_usuario_y_redirige(self):
        """Un POST válido crea el usuario, inicia sesión y redirige a la lista."""
        response = self.client.post(reverse("reservas:registro"), {
            "username":  "vecino_nuevo",
            "password1": "Passw0rd_Test!",
            "password2": "Passw0rd_Test!",
        })
        self.assertRedirects(response, reverse("reservas:lista"))
        self.assertTrue(User.objects.filter(username="vecino_nuevo").exists())

    def test_registro_inicia_sesion_automaticamente(self):
        """Tras un registro exitoso el vecino queda autenticado sin pasar por login."""
        self.client.post(reverse("reservas:registro"), {
            "username":  "vecino_auto",
            "password1": "Passw0rd_Test!",
            "password2": "Passw0rd_Test!",
        })
        # Si la sesión tiene '_auth_user_id' el usuario está logueado
        self.assertIn("_auth_user_id", self.client.session)

    def test_registro_contrasenas_no_coinciden(self):
        """Si password1 != password2 el formulario se rechaza y no se crea usuario."""
        response = self.client.post(reverse("reservas:registro"), {
            "username":  "vecino_mal",
            "password1": "Passw0rd_Test!",
            "password2": "OtraDistinta99!",
        })
        self.assertEqual(response.status_code, 200)          # sigue en la misma página
        self.assertFalse(User.objects.filter(username="vecino_mal").exists())

    def test_registro_username_duplicado(self):
        """Un username ya existente en BD provoca error de validación."""
        User.objects.create_user("duplicado", password="Passw0rd_Test!")
        response = self.client.post(reverse("reservas:registro"), {
            "username":  "duplicado",
            "password1": "Passw0rd_Test!",
            "password2": "Passw0rd_Test!",
        })
        self.assertEqual(response.status_code, 200)
        self.assertEqual(User.objects.filter(username="duplicado").count(), 1)

    def test_registro_contrasena_demasiado_comun(self):
        """Django rechaza contraseñas triviales como '12345678'."""
        response = self.client.post(reverse("reservas:registro"), {
            "username":  "vecino_debil",
            "password1": "12345678",
            "password2": "12345678",
        })
        self.assertEqual(response.status_code, 200)
        self.assertFalse(User.objects.filter(username="vecino_debil").exists())

    def test_registro_contrasena_solo_numerica(self):
        """NumericPasswordValidator rechaza contraseñas enteramente numéricas."""
        response = self.client.post(reverse("reservas:registro"), {
            "username":  "vecino_numerico",
            "password1": "98765432100",
            "password2": "98765432100",
        })
        self.assertEqual(response.status_code, 200)
        self.assertFalse(User.objects.filter(username="vecino_numerico").exists())

    def test_registro_usuario_autenticado_redirige(self):
        """Un vecino ya logueado que visita /registro/ es redirigido a la lista."""
        User.objects.create_user("ya_logueado", password="Passw0rd_Test!")
        self.client.login(username="ya_logueado", password="Passw0rd_Test!")
        response = self.client.get(reverse("reservas:registro"))
        self.assertRedirects(response, reverse("reservas:lista"))

    def test_contrasena_no_guardada_en_texto_plano(self):
        """La contraseña almacenada en BD nunca coincide con el texto en claro."""
        self.client.post(reverse("reservas:registro"), {
            "username":  "vecino_hash",
            "password1": "Passw0rd_Test!",
            "password2": "Passw0rd_Test!",
        })
        usuario = User.objects.get(username="vecino_hash")
        # El campo password contiene el hash, nunca la contraseña original
        self.assertNotEqual(usuario.password, "Passw0rd_Test!")
        # El hash sigue el formato pbkdf2_sha256$iteraciones$sal$hash
        self.assertTrue(usuario.password.startswith("pbkdf2_sha256$"))


# ─────────────────────────────────────────────────────────────────────────────
# TESTS DE LOGIN
# ─────────────────────────────────────────────────────────────────────────────

class LoginViewTests(TestCase):
    """Verifica el formulario de inicio de sesión."""

    def setUp(self):
        self.usuario = User.objects.create_user(
            username="vecino1", password="Passw0rd_Test!"
        )
        self.url_login = reverse("reservas:login")

    def test_get_muestra_formulario_login(self):
        """GET /login/ devuelve 200 con el formulario."""
        response = self.client.get(self.url_login)
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "<form")

    def test_login_credenciales_correctas_redirige(self):
        """Credenciales válidas redirigen a la lista de reservas."""
        response = self.client.post(self.url_login, {
            "username": "vecino1",
            "password": "Passw0rd_Test!",
        })
        self.assertRedirects(response, reverse("reservas:lista"))

    def test_login_deja_sesion_activa(self):
        """Tras login correcto la sesión Django contiene el ID del usuario."""
        self.client.post(self.url_login, {
            "username": "vecino1",
            "password": "Passw0rd_Test!",
        })
        self.assertIn("_auth_user_id", self.client.session)
        self.assertEqual(
            int(self.client.session["_auth_user_id"]), self.usuario.pk
        )

    def test_login_contrasena_incorrecta(self):
        """Contraseña errónea devuelve 200 (sigue en login) sin sesión activa."""
        response = self.client.post(self.url_login, {
            "username": "vecino1",
            "password": "ContraseñaMAL!",
        })
        self.assertEqual(response.status_code, 200)
        self.assertNotIn("_auth_user_id", self.client.session)

    def test_login_usuario_inexistente(self):
        """Un username que no existe en BD devuelve 200 sin sesión activa."""
        response = self.client.post(self.url_login, {
            "username": "fantasma",
            "password": "Passw0rd_Test!",
        })
        self.assertEqual(response.status_code, 200)
        self.assertNotIn("_auth_user_id", self.client.session)

    def test_login_campos_vacios(self):
        """POST con campos vacíos devuelve 200 sin sesión activa."""
        response = self.client.post(self.url_login, {
            "username": "",
            "password": "",
        })
        self.assertEqual(response.status_code, 200)
        self.assertNotIn("_auth_user_id", self.client.session)

    def test_login_usuario_autenticado_redirige(self):
        """Un vecino ya logueado que accede a /login/ es redirigido automáticamente."""
        self.client.login(username="vecino1", password="Passw0rd_Test!")
        response = self.client.get(self.url_login)
        self.assertRedirects(response, reverse("reservas:lista"))


# ─────────────────────────────────────────────────────────────────────────────
# TESTS DE LOGOUT
# ─────────────────────────────────────────────────────────────────────────────

class LogoutViewTests(TestCase):
    """Verifica el cierre de sesión."""

    def setUp(self):
        self.usuario = User.objects.create_user(
            username="vecino1", password="Passw0rd_Test!"
        )
        self.client.login(username="vecino1", password="Passw0rd_Test!")

    def test_logout_destruye_sesion(self):
        """POST /logout/ elimina la sesión activa."""
        self.assertIn("_auth_user_id", self.client.session)
        self.client.post(reverse("reservas:logout"), follow=True)
        self.assertNotIn("_auth_user_id", self.client.session)

    def test_logout_redirige_a_login(self):
        """Tras logout el usuario es redirigido a /login/ (LOGOUT_REDIRECT_URL='login')."""
        response = self.client.post(reverse("reservas:logout"), follow=True)
        # LOGOUT_REDIRECT_URL = "login" (nombre sin namespace en settings)
        # sigue la cadena de redirecciones y comprueba que aterriza en /login/
        self.assertEqual(response.status_code, 200)
        self.assertIn("/login/", response.wsgi_request.path)


# ─────────────────────────────────────────────────────────────────────────────
# TESTS DE PROTECCIÓN DE VISTAS (acceso anónimo)
# ─────────────────────────────────────────────────────────────────────────────

class AccesoAnonimoTests(TestCase):
    """Verifica que las vistas protegidas bloquean a usuarios no autenticados."""

    def setUp(self):
        self.usuario = User.objects.create_user(
            username="vecino1", password="Passw0rd_Test!"
        )
        self.pista = Pista.objects.create(nombre="Pista 1", activa=True)
        self.reserva = Reserva.objects.create(
            pista=self.pista,
            usuario=self.usuario,
            fecha=date(2026, 12, 1),
            hora_inicio=time(10, 0),
            hora_fin=time(11, 0),
        )

    def _url_login_con_next(self, next_url):
        """Genera la URL de redirección esperada con parámetro ?next=.
        LOGIN_URL = 'login' en settings (sin namespace), Django resuelve a /login/.
        """
        return f"/login/?next={next_url}"

    def test_lista_requiere_login(self):
        """GET / sin sesión redirige a /login/?next=/."""
        url = reverse("reservas:lista")
        response = self.client.get(url)
        self.assertRedirects(response, self._url_login_con_next(url))

    def test_crear_reserva_requiere_login(self):
        """GET /reservas/nueva/ sin sesión redirige a login."""
        url = reverse("reservas:crear")
        response = self.client.get(url)
        self.assertRedirects(response, self._url_login_con_next(url))

    def test_cancelar_reserva_requiere_login(self):
        """GET /reservas/<pk>/cancelar/ sin sesión redirige a login."""
        url = reverse("reservas:cancelar", args=[self.reserva.pk])
        response = self.client.get(url)
        self.assertRedirects(response, self._url_login_con_next(url))

    def test_post_crear_reserva_anonimo_redirige(self):
        """POST /reservas/nueva/ sin sesión no crea nada y redirige."""
        url = reverse("reservas:crear")
        response = self.client.post(url, {
            "pista": self.pista.pk,
            "fecha": "2026-12-15",
            "hora_inicio": "10:00",
            "hora_fin": "11:00",
        })
        self.assertRedirects(response, self._url_login_con_next(url))
        self.assertEqual(Reserva.objects.count(), 1)   # solo la del setUp


# ─────────────────────────────────────────────────────────────────────────────
# TESTS DE MODELOS Y POO (existentes, conservados)
# ─────────────────────────────────────────────────────────────────────────────

class ReservaModelTests(TestCase):
    def setUp(self):
        self.usuario = User.objects.create_user("vecino", password="Prueba123!")
        self.pista = Pista.objects.create(nombre="Pista 1", activa=True)

    def test_fin_posterior_al_inicio(self):
        reserva = Reserva(
            pista=self.pista,
            usuario=self.usuario,
            fecha=date(2026, 12, 1),
            hora_inicio=time(11, 0),
            hora_fin=time(10, 0),
        )
        with self.assertRaises(ValidationError):
            reserva.full_clean()

    def test_rechaza_solapamiento(self):
        Reserva.objects.create(
            pista=self.pista,
            usuario=self.usuario,
            fecha=date(2026, 12, 1),
            hora_inicio=time(10, 0),
            hora_fin=time(11, 0),
        )
        reserva = Reserva(
            pista=self.pista,
            usuario=self.usuario,
            fecha=date(2026, 12, 1),
            hora_inicio=time(10, 30),
            hora_fin=time(11, 30),
        )
        with self.assertRaises(ValidationError):
            reserva.full_clean()

    def test_duracion_minutos(self):
        reserva = Reserva(hora_inicio=time(9, 15), hora_fin=time(10, 45))
        self.assertEqual(reserva.duracion_minutos(), 90)

    def test_rechaza_hora_inicio_igual_a_hora_fin_existente(self):
        """No permite que una nueva reserva empiece en el mismo minuto exacto que termina la anterior."""
        Reserva.objects.create(
            pista=self.pista,
            usuario=self.usuario,
            fecha=date(2026, 12, 1),
            hora_inicio=time(10, 0),
            hora_fin=time(11, 0),
        )
        reserva_siguiente = Reserva(
            pista=self.pista,
            usuario=self.usuario,
            fecha=date(2026, 12, 1),
            hora_inicio=time(11, 0),
            hora_fin=time(12, 0),
        )
        with self.assertRaises(ValidationError):
            reserva_siguiente.full_clean()

    def test_rechaza_hora_fin_igual_a_hora_inicio_existente(self):
        """No permite que una nueva reserva termine en el mismo minuto exacto que empieza la siguiente."""
        Reserva.objects.create(
            pista=self.pista,
            usuario=self.usuario,
            fecha=date(2026, 12, 1),
            hora_inicio=time(12, 0),
            hora_fin=time(13, 0),
        )
        reserva_previa = Reserva(
            pista=self.pista,
            usuario=self.usuario,
            fecha=date(2026, 12, 1),
            hora_inicio=time(11, 0),
            hora_fin=time(12, 0),
        )
        with self.assertRaises(ValidationError):
            reserva_previa.full_clean()
