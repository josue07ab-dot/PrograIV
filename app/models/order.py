"""
TecnoAccesorios - Modelo de pedidos
-----------------------------------
Los pedidos se CREAN solo en services/purchase_service.py, dentro de una
transacción. Este modelo guarda filas y las consulta.
Reglas:
  * order_items guarda el nombre y el precio del momento de la compra.
  * Un cliente solo puede leer SUS pedidos: toda consulta de cliente
    filtra por user_id además del id del pedido.
Responsable: Limberth Arce Orúe (creación y confirmación) ·
             Andrea Córdoba Sevilla (historial en Mi cuenta) ·
             Josué Abarca Barahona (consulta en el panel admin)
"""
from ..db import get_db  # noqa: F401  (se usará al completar)

# ---------------------------------------------------------------------------
# POR COMPLETAR
#   insert_order(db, user_id, data, total, checkout_token) -> order_id
#   insert_item(db, order_id, product_id, name, unit_price, quantity)
#   get_for_customer(order_id, user_id)       (None si el pedido es de otro)
#   get_items(order_id)
#   list_for_customer(user_id)                (Mi cuenta)
#   list_all()  y  get_for_admin(order_id)    (panel administrativo)
#   get_by_checkout_token(token)              (evita pedidos duplicados)
# ---------------------------------------------------------------------------
