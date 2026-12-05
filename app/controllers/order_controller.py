"""
TecnoAccesorios - Controlador de pedidos (compra)
-------------------------------------------------
Rutas (cliente con sesión):
  GET  /checkout                       Formulario y resumen calculado en el servidor
  POST /checkout                       Valida y llama a purchase_service.place_order()
  GET  /order/<id>/confirmation        Solo si el pedido es del cliente en sesión
Reglas:
  * Total desde SQLite, nunca desde el formulario.
  * POST -> redirección a la confirmación (recargar no crea otro pedido).
  * checkout_token oculto en el formulario: el mismo envío no se registra dos veces.
  * Carrito vacío: no se permite comprar.
Responsable: Limberth Arce Orúe
"""
from flask import Blueprint

from ..security import role_required
from ._construction import under_construction

bp = Blueprint("orders", __name__)


@bp.route("/checkout", methods=["GET", "POST"])
@role_required("customer")
def checkout():
    return under_construction("Finalizar compra", "Limberth Arce Orúe", [
        "Formulario: name, email, phone, address, accept y checkout_token (con csrf_token).",
        "Validación en el servidor con mensajes por campo.",
        "Transacción en services/purchase_service.py: revisar stock, crear pedido y detalle, descontar existencias y vaciar el carrito.",
        "Stock insuficiente: ROLLBACK, conservar el carrito y mostrar un mensaje útil.",
        "Redirigir a /order/<id>/confirmation; nadie más puede ver ese pedido.",
    ])
