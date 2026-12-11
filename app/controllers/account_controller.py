"""
TecnoAccesorios - Controlador de Mi cuenta (cliente)
----------------------------------------------------
Rutas:
  GET  /account                    Datos y SUS pedidos
  POST /account/name               Cambiar nombre
  POST /account/password           Cambiar contraseña (actual, nueva y confirmación)
  GET  /account/orders/<id>        Detalle de un pedido propio (404 si es de otro)
Historial de pedidos (Bianka):
  * Siempre se consulta con g.user["id"] (el usuario en sesión): nunca con
    un id de cliente que envíe el navegador.
  * El detalle busca el pedido por su id Y por el cliente. Si el pedido no
    existe o es de otro cliente, la respuesta es la misma: 404.
  * Los precios y nombres del detalle son los de la compra (order_items),
    no los actuales del catálogo.
Responsable: Andrea Córdoba Sevilla (datos, nombre y contraseña) ·
             Bianka Martínez Gamboa (historial y detalle de pedidos)
"""
from flask import (Blueprint, abort, flash, g, redirect, render_template, request,
                   session, url_for)

from ..models import order as order_model
from ..models import user as user_model
from ..security import role_required

bp = Blueprint("account", __name__, url_prefix="/account")

# Color de la etiqueta de estado. El texto siempre acompaña al color,
# así el estado no se comunica solo con color.
STATUS_BADGES = {
    "confirmed": "text-bg-primary",
    "shipped": "text-bg-info",
    "delivered": "text-bg-success",
    "cancelled": "text-bg-secondary",
}


@bp.get("")
@role_required("customer")
def overview():
    # Solo los pedidos del cliente en sesión, del más reciente al más antiguo
    orders = order_model.list_for_customer(g.user["id"])
    return render_template(
        "account/overview.html",
        orders=orders,
        status_labels=order_model.STATUS_LABELS,
        status_badges=STATUS_BADGES,
    )


@bp.get("/orders/<int:order_id>")
@role_required("customer")
def order_detail(order_id):
    order = order_model.get_for_customer(order_id, g.user["id"])
    if order is None:
        abort(404)  # no existe o es de otro cliente: no se revela cuál de las dos
    # get_items() no filtra por cliente: se llama solo después de comprobar que el pedido es suyo
    return render_template(
        "account/order_detail.html",
        order=order,
        items=order_model.get_items(order_id),
        status_label=order_model.STATUS_LABELS.get(order["status"], order["status"]),
        status_badge=STATUS_BADGES.get(order["status"], "text-bg-secondary"),
    )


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
