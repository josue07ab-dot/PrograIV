"""
TecnoAccesorios - Controlador de pedidos (compra)
-------------------------------------------------
Rutas (cliente con sesión):
  GET  /checkout                     Formulario y resumen calculado en el servidor
  POST /checkout                     Valida y llama a purchase_service.place_order()
  GET  /order/<id>/confirmation      Solo si el pedido es del cliente en sesión (si no, 404)
Protección contra pedidos duplicados:
  * Cada formulario lleva un checkout_token único que también se guarda en la sesión.
  * orders.checkout_token es UNIQUE: el mismo envío nunca crea dos pedidos.
  * Después del POST se redirige (recargar la confirmación no vuelve a comprar).
Responsable: Limberth Arce Orúe
"""
import re
import secrets

from flask import (Blueprint, abort, flash, g, redirect, render_template, request,
                   session, url_for)

from ..db import get_db
from ..models import cart as cart_model
from ..models import order as order_model
from ..security import role_required
from ..services import purchase_service

bp = Blueprint("orders", __name__)

EMAIL_RE = re.compile(r"^[^\s@]+@[^\s@]+\.[^\s@]{2,}$")
PHONE_RE = re.compile(r"^\d{4}-?\d{4}$")


def validate_checkout(form):
    """Valida el formulario en el servidor. Devuelve (datos_limpios, errores)."""
    data = {
        "name": form.get("name", "").strip(),
        "email": form.get("email", "").strip().lower(),
        "phone": form.get("phone", "").strip(),
        "address": form.get("address", "").strip(),
    }
    errors = {}
    if not data["name"]:
        errors["name"] = "Ingresá tu nombre completo."
    elif not 3 <= len(data["name"]) <= 80:
        errors["name"] = "El nombre debe tener de 3 a 80 caracteres."

    if not data["email"]:
        errors["email"] = "Ingresá tu correo electrónico."
    elif len(data["email"]) > 120 or not EMAIL_RE.match(data["email"]):
        errors["email"] = "El correo no tiene un formato válido (ejemplo: nombre@correo.com)."

    if not data["phone"]:
        errors["phone"] = "Ingresá un número de teléfono."
    elif not PHONE_RE.match(data["phone"]):
        errors["phone"] = "El teléfono debe tener 8 dígitos (ejemplo: 8888-8888)."

    if not data["address"]:
        errors["address"] = "Ingresá la dirección de entrega."
    elif not 10 <= len(data["address"]) <= 200:
        errors["address"] = "La dirección debe tener de 10 a 200 caracteres (provincia, cantón y señas)."

    if form.get("accept") != "on":
        errors["accept"] = "Debés confirmar que entendés que es una compra académica sin pago real."
    return data, errors


def _new_token():
    token = secrets.token_urlsafe(24)
    session["checkout_token"] = token
    return token


@bp.route("/checkout", methods=["GET", "POST"])
@role_required("customer")
def checkout():
    user_id = g.user["id"]
    summary = cart_model.get_summary(user_id)

    if request.method == "POST":
        token = request.form.get("checkout_token", "")

        # Reenvío del mismo formulario después de comprar: mostrar el pedido ya creado
        if not token or token != session.get("checkout_token"):
            existing = order_model.get_by_checkout_token(get_db(), token) if token else None
            if existing is not None and existing["user_id"] == user_id:
                flash("Este pedido ya se había registrado; no se creó otro.", "info")
                return redirect(url_for("orders.confirmation", order_id=existing["id"]))
            flash("El formulario de compra venció. Revisá los datos y confirmá de nuevo.", "warning")
            return redirect(url_for("orders.checkout"))

        data, errors = validate_checkout(request.form)
        if errors:
            flash(f"El formulario tiene {len(errors)} campo(s) por corregir.", "danger")
            return render_template("orders/checkout.html", form=data, errors=errors,
                                   checkout_token=token, accepted=request.form.get("accept") == "on",
                                   **summary)

        try:
            order_id = purchase_service.place_order(user_id, data, token)
        except purchase_service.PurchaseError as error:
            # Nada se guardó y el carrito sigue igual
            flash(str(error), "danger")
            return redirect(url_for("cart.view"))

        session.pop("checkout_token", None)
        flash("¡Compra confirmada! Guardamos tu pedido.", "success")
        return redirect(url_for("orders.confirmation", order_id=order_id))

    # ---------- GET ----------
    if not summary["lines"]:
        flash("Tu carrito está vacío; agregá productos antes de finalizar la compra.", "warning")
        return redirect(url_for("cart.view"))
    if summary["has_problems"]:
        flash("Hay productos del carrito que necesitan corrección antes de comprar.", "warning")
        return redirect(url_for("cart.view"))

    form = {"name": g.user["name"], "email": g.user["email"], "phone": "", "address": ""}
    return render_template("orders/checkout.html", form=form, errors={},
                           checkout_token=_new_token(), accepted=False, **summary)


@bp.get("/order/<int:order_id>/confirmation")
@role_required("customer")
def confirmation(order_id):
    order = order_model.get_for_customer(order_id, g.user["id"])
    if order is None:
        abort(404)  # no existe o es de otro cliente: no se revela cuál de las dos
    return render_template("orders/confirmation.html", order=order,
                           items=order_model.get_items(order_id),
                           status_label=order_model.STATUS_LABELS.get(order["status"], order["status"]))
