"""
TecnoAccesorios - Controlador del carrito
-----------------------------------------
Rutas (todas exigen cliente con sesión iniciada):
  GET  /cart          Ver el carrito
  POST /cart/add      product_id, quantity
  POST /cart/update   product_id, quantity
  POST /cart/remove   product_id
Después de cada POST: redirigir (patrón POST-redirección-GET).
El carrito SIEMPRE es el del usuario en sesión (g.user['id']); nunca se
recibe un id de carrito desde el navegador.
Responsable: Limberth Arce Orúe
"""
from flask import Blueprint, flash, redirect, request, url_for

from ..security import role_required
from ._construction import under_construction

bp = Blueprint("cart", __name__, url_prefix="/cart")


@bp.get("")
@role_required("customer")
def view():
    return under_construction("Carrito", "Limberth Arce Orúe", [
        "Listar líneas con cart_model.get_lines(g.user['id']): precio y subtotal desde SQLite.",
        "POST /cart/add: acumular cantidad; validar entero > 0 y <= existencias; producto activo.",
        "POST /cart/update y /cart/remove con csrf_token y redirección al carrito.",
        "Estado vacío y botón Finalizar compra.",
        "El carrito se conserva al cerrar sesión y en otro navegador (está en SQLite).",
    ])


@bp.post("/add")
@role_required("customer")
def add():
    # PROVISIONAL: reemplazar por la lógica real con cart_model.add_item()
    product_id = request.form.get("product_id", type=int)
    flash("El carrito todavía está en construcción.", "warning")
    if product_id:
        return redirect(url_for("catalog.detail", product_id=product_id))
    return redirect(url_for("catalog.catalog"))
