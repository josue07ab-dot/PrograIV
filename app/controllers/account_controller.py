"""
TecnoAccesorios - Controlador de Mi cuenta (cliente)
----------------------------------------------------
Rutas:
  GET  /account                    Datos y SUS pedidos
  POST /account/name               Cambiar nombre
  POST /account/password           Cambiar contraseña (actual, nueva y confirmación)
  GET  /account/orders/<id>        Detalle de un pedido propio (404 si es de otro)
Responsable: Andrea Córdoba Sevilla (datos, nombre y contraseña) ·
             Bianka Martínez Gamboa (historial y detalle de pedidos)
"""
from flask import (Blueprint, flash, g, redirect, render_template, request,
                   session, url_for)

from ..models import user as user_model
from ..security import role_required

bp = Blueprint("account", __name__, url_prefix="/account")


@bp.get("")
@role_required("customer")
def overview():
    # BIANKA: aquí se agrega la lista de pedidos, por ejemplo
    #   orders = order_model.list_for_customer(g.user["id"])
    # y se pasa a la plantilla con render_template(..., orders=orders).
    return render_template("account/overview.html")


@bp.post("/name")
@role_required("customer")
def change_name():
    name = request.form.get("name", "").strip()

    if not 2 <= len(name) <= 80:
        flash("El nombre debe tener entre 2 y 80 caracteres.", "danger")
        return redirect(url_for("account.overview"))

    user_model.update_name(g.user["id"], name)
    flash("Nombre actualizado.", "success")
    return redirect(url_for("account.overview"))


@bp.post("/password")
@role_required("customer")
def change_password():
    current = request.form.get("current_password", "")
    new = request.form.get("new_password", "")
    confirm = request.form.get("new_password_confirm", "")

    # La contraseña actual se verifica contra el hash guardado
    if not user_model.verify_password(g.user["id"], current):
        flash("La contraseña actual es incorrecta.", "danger")
    elif not 15 <= len(new) <= 128:
        flash("La contraseña nueva debe tener entre 15 y 128 caracteres.", "danger")
    elif new != confirm:
        flash("La confirmación no coincide con la contraseña nueva.", "danger")
    elif new == current:
        flash("La contraseña nueva debe ser distinta de la actual.", "danger")
    else:
        user_model.update_password(g.user["id"], new)
        # Se renueva la sesión después de cambiar la clave
        user_id = g.user["id"]
        session.clear()
        session["user_id"] = user_id
        session.permanent = True
        flash("Contraseña actualizada.", "success")

    return redirect(url_for("account.overview"))