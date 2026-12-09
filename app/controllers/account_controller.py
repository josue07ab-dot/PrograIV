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
from flask import Blueprint, abort, g, render_template

from ..models import order as order_model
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