"""
TecnoAccesorios - Controlador de autenticación
----------------------------------------------
Rutas:
  GET  /register   Formulario de registro
  POST /register   Crea un cliente (rol SIEMPRE 'customer')
  GET  /login      Formulario de acceso
  POST /login      Verifica credenciales, bloqueo temporal por intentos
  POST /logout     Cierra la sesión
Reglas clave (ver enunciado del Avance 2):
  * Al iniciar sesión: session.clear(); session["user_id"] = id;
    session.permanent = True   (activa la caducidad de 30 minutos)
  * En la sesión solo va user_id: nunca contraseñas ni hashes.
  * Mensaje genérico ante credenciales incorrectas.
  * Bloqueo: LOGIN_MAX_ATTEMPTS intentos en LOGIN_LOCK_MINUTES (config.py),
    por correo y por IP (request.remote_addr).
  * Volver a "next" solo si es una ruta interna (empieza con "/").
Responsable: Andrea Córdoba Sevilla
"""
from flask import Blueprint, redirect, session, url_for

from ._construction import under_construction

bp = Blueprint("auth", __name__)


@bp.route("/register", methods=["GET", "POST"])
def register():
    return under_construction("Registrarse", "Andrea Córdoba Sevilla", [
        "Formulario: name, email, password, password_confirm (con csrf_token).",
        "Validar en el servidor: nombre 2-80, correo válido y no repetido, contraseña 15-128 y confirmación igual.",
        "Guardar con user_model.create_customer(): rol 'customer' y hash scrypt.",
        "Ignorar cualquier campo 'role' enviado por el navegador.",
        "Mensajes claros por campo; redirigir a Ingresar al terminar.",
    ])


@bp.route("/login", methods=["GET", "POST"])
def login():
    return under_construction("Ingresar", "Andrea Córdoba Sevilla", [
        "Formulario: email y password (con csrf_token).",
        "Verificar con check_password_hash; mensaje genérico si falla.",
        "Bloqueo temporal por correo e IP según LOGIN_MAX_ATTEMPTS y LOGIN_LOCK_MINUTES.",
        "Rechazar cuentas inactivas con el mismo mensaje genérico.",
        "session.clear(), session['user_id'] = id, session.permanent = True.",
        "Redirigir a 'next' solo si es interna; si no, a Mi cuenta o al panel según el rol.",
    ])


@bp.post("/logout")
def logout():
    # Ya funcional: limpia la sesión completa
    session.clear()
    return redirect(url_for("catalog.home"))
