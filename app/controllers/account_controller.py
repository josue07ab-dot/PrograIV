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
from flask import Blueprint

from ..security import role_required
from ._construction import under_construction

bp = Blueprint("account", __name__, url_prefix="/account")


@bp.get("")
@role_required("customer")
def overview():
    return under_construction("Mi cuenta", "Andrea Córdoba Sevilla y Bianka Martínez Gamboa", [
        "Mostrar nombre y correo del cliente en sesión (g.user).",
        "Listar solo sus pedidos con order_model.list_for_customer(g.user['id']).",
        "Formulario para cambiar el nombre (POST /account/name).",
        "Formulario para cambiar la contraseña: actual, nueva (15-128) y confirmación (POST /account/password).",
        "Detalle de pedido: buscar por id Y user_id; si es de otro cliente, 404.",
    ])
