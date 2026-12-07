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
import re

from flask import (Blueprint, current_app, flash, redirect, render_template,
                   request, session, url_for)
from werkzeug.security import check_password_hash

from ..models import user as user_model

bp = Blueprint("auth", __name__)

EMAIL_PATTERN = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


@bp.route("/register", methods=["GET", "POST"])
def register():
    errors = {}
    form = {"name": "", "email": ""}

    if request.method == "POST":
        # Solo se leen estos campos: cualquier 'role' enviado se ignora
        name = request.form.get("name", "").strip()
        email = user_model.normalize_email(request.form.get("email", ""))
        password = request.form.get("password", "")
        confirm = request.form.get("password_confirm", "")
        form = {"name": name, "email": email}

        if not 2 <= len(name) <= 80:
            errors["name"] = "El nombre debe tener entre 2 y 80 caracteres."
        if not EMAIL_PATTERN.match(email) or not 3 <= len(email) <= 120:
            errors["email"] = "Escriba un correo válido."
        elif user_model.email_exists(email):
            errors["email"] = "Ese correo ya está registrado."
        if not 15 <= len(password) <= 128:
            errors["password"] = "La contraseña debe tener entre 15 y 128 caracteres."
        elif password != confirm:
            errors["password_confirm"] = "Las contraseñas no coinciden."

        if not errors:
            user_model.create_customer(name, email, password)
            flash("Cuenta creada. Ya puede ingresar.", "success")
            return redirect(url_for("auth.login"))

    return render_template("auth/register.html", errors=errors, form=form)


def _safe_next(target):
    """Acepta 'next' solo si es una ruta interna (evita redirecciones a otros sitios)."""
    if target and target.startswith("/") and not target.startswith("//") and "\\" not in target:
        return target
    return None


@bp.route("/login", methods=["GET", "POST"])
def login():
    next_url = _safe_next(request.values.get("next"))

    if request.method == "POST":
        email = user_model.normalize_email(request.form.get("email", ""))
        password = request.form.get("password", "")
        ip = request.remote_addr

        max_attempts = current_app.config["LOGIN_MAX_ATTEMPTS"]
        lock_minutes = current_app.config["LOGIN_LOCK_MINUTES"]

        # 1. ¿Está bloqueado por demasiados intentos?
        if user_model.count_recent_failures(email, ip, lock_minutes) >= max_attempts:
            flash(f"Demasiados intentos fallidos. Intente de nuevo en {lock_minutes} minutos.", "danger")
            return render_template("auth/login.html", email=email, next_url=next_url), 429

        # 2. Verificar credenciales (mismo mensaje si no existe, está inactiva o falla la clave)
        user = user_model.get_by_email_with_hash(email)
        valid = (user is not None and user["active"] == 1
                 and check_password_hash(user["password_hash"], password))

        if not valid:
            user_model.record_failed_attempt(email, ip)
            flash("Correo o contraseña incorrectos.", "danger")
            return render_template("auth/login.html", email=email, next_url=next_url)

        # 3. Acceso correcto
        user_model.clear_failed_attempts(email)
        session.clear()
        session["user_id"] = user["id"]
        session.permanent = True

        if next_url:
            return redirect(next_url)
        if user["role"] == "admin":
            return redirect(url_for("admin.dashboard"))      # CONFIRMAR nombre
        return redirect(url_for("account.overview"))        # CONFIRMAR nombre

    return render_template("auth/login.html", email="", next_url=next_url)


@bp.post("/logout")
def logout():
    # Ya funcional: limpia la sesión completa
    session.clear()
    return redirect(url_for("catalog.home"))