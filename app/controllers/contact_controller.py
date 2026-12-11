"""
TecnoAccesorios - Controlador de contacto (público)
---------------------------------------------------
Rutas:
  GET  /contact   Formulario
  POST /contact   Valida, guarda en SQLite y redirige
La confirmación se muestra SOLO si contact_model.save() terminó bien.
Si falla la escritura: mensaje de error y el formulario conserva lo escrito.
Responsable: Josué Abarca Barahona
"""
import re
import sqlite3

from flask import Blueprint, flash, redirect, render_template, request, url_for

from ..models import contact as contact_model

bp = Blueprint("contact", __name__)

EMAIL_RE = re.compile(r"^[^\s@]+@[^\s@]+\.[^\s@]{2,}$")


def _has_control_chars(text):
    return any(ord(ch) < 32 for ch in text)


def validate_contact(form):
    """Valida en el servidor. Devuelve (datos_limpios, errores)."""
    data = {
        "name": form.get("name", "").strip(),
        "email": form.get("email", "").strip().lower(),
        "subject": form.get("subject", "").strip(),
        "message": form.get("message", "").replace("\r\n", "\n").strip(),
    }
    errors = {}

    if not 2 <= len(data["name"]) <= 80 or _has_control_chars(data["name"]):
        errors["name"] = "El nombre debe tener de 2 a 80 caracteres."
    if len(data["email"]) > 120 or not EMAIL_RE.match(data["email"]) or _has_control_chars(data["email"]):
        errors["email"] = "El correo no tiene un formato válido (ejemplo: nombre@correo.com)."
    if not 3 <= len(data["subject"]) <= 120 or _has_control_chars(data["subject"]):
        errors["subject"] = "El asunto debe tener de 3 a 120 caracteres."
    if not 10 <= len(data["message"]) <= 2000:
        errors["message"] = "El mensaje debe tener de 10 a 2000 caracteres."
    return data, errors


@bp.route("/contact", methods=["GET", "POST"])
def contact():
    if request.method == "POST":
        data, errors = validate_contact(request.form)
        if errors:
            flash(f"El formulario tiene {len(errors)} campo(s) por corregir.", "danger")
            return render_template("contact/contact.html", form=data, errors=errors), 400

        try:
            contact_model.save(data["name"], data["email"], data["subject"], data["message"])
        except sqlite3.Error:
            # No se guardó: no se confirma nada y el formulario conserva lo escrito
            flash("No pudimos guardar tu mensaje. Intentá de nuevo en unos minutos.", "danger")
            return render_template("contact/contact.html", form=data, errors={}), 500

        flash("¡Gracias! Recibimos tu mensaje y te responderemos pronto.", "success")
        return redirect(url_for("contact.contact"))

    return render_template("contact/contact.html",
                           form={"name": "", "email": "", "subject": "", "message": ""}, errors={})
