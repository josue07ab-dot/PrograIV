"""
TecnoAccesorios - Controlador del carrito
-----------------------------------------
Rutas (todas exigen cliente con sesión iniciada):
  GET  /cart          Ver el carrito
  POST /cart/add      product_id, quantity
  POST /cart/update   product_id, action (increase | decrease | set), quantity
  POST /cart/remove   product_id
  POST /cart/clear    Vaciar el carrito
Después de cada POST se redirige (patrón POST-redirección-GET).
El carrito SIEMPRE es el del usuario en sesión (g.user["id"]). Cualquier
precio o total que envíe el navegador se ignora.
Responsable: Limberth Arce Orúe
"""
from flask import Blueprint, flash, g, redirect, render_template, request, url_for

from ..models import cart as cart_model
from ..security import role_required

bp = Blueprint("cart", __name__, url_prefix="/cart")


@bp.get("")
@role_required("customer")
def view():
    summary = cart_model.get_summary(g.user["id"])
    return render_template("cart/cart.html", **summary)


@bp.post("/add")
@role_required("customer")
def add():
    product_id = request.form.get("product_id", type=int)
    if not product_id:
        flash("Producto no válido.", "danger")
        return redirect(url_for("catalog.catalog"))

    back = url_for("catalog.detail", product_id=product_id)
    quantity = cart_model.parse_quantity(request.form.get("quantity"))
    if quantity is None:
        flash("La cantidad debe ser un número entero mayor o igual a 1.", "danger")
        return redirect(back)

    try:
        name = cart_model.add_item(g.user["id"], product_id, quantity)
    except cart_model.CartError as error:
        flash(str(error), "danger")
        return redirect(back)

    flash(f"“{name}” se agregó al carrito ({quantity} unidad(es)).", "success")
    return redirect(back)


@bp.post("/update")
@role_required("customer")
def update():
    product_id = request.form.get("product_id", type=int)
    action = request.form.get("action", "set")
    current = cart_model.get_quantity(g.user["id"], product_id) if product_id else 0
    if not current:
        flash("Ese producto ya no está en tu carrito.", "warning")
        return redirect(url_for("cart.view"))

    # Los botones − y + se calculan desde la cantidad guardada, no desde el navegador
    if action == "increase":
        quantity = current + 1
    elif action == "decrease":
        quantity = current - 1
        if quantity < 1:
            flash("La cantidad mínima es 1. Para quitar el producto usá Eliminar.", "warning")
            return redirect(url_for("cart.view"))
    else:
        quantity = cart_model.parse_quantity(request.form.get("quantity"))
        if quantity is None:
            flash("La cantidad debe ser un número entero mayor o igual a 1. "
                  "Para quitar el producto usá Eliminar.", "danger")
            return redirect(url_for("cart.view"))

    try:
        cart_model.set_quantity(g.user["id"], product_id, quantity)
    except cart_model.CartError as error:
        flash(str(error), "danger")
    return redirect(url_for("cart.view"))


@bp.post("/remove")
@role_required("customer")
def remove():
    product_id = request.form.get("product_id", type=int)
    if product_id and cart_model.remove_item(g.user["id"], product_id):
        flash("Producto eliminado del carrito.", "info")
    return redirect(url_for("cart.view"))


@bp.post("/clear")
@role_required("customer")
def clear():
    cart_model.clear(g.user["id"])
    flash("Se vació el carrito.", "info")
    return redirect(url_for("cart.view"))
