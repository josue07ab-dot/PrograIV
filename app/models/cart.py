"""
TecnoAccesorios - Modelo del carrito persistente
------------------------------------------------
Cada cliente tiene UN carrito (carts.user_id es único) guardado en SQLite,
así lo recupera al volver a ingresar, incluso desde otro navegador.
Reglas:
  * Agregar un producto repetido ACUMULA la cantidad (cart_items es único
    por carrito y producto).
  * Cantidades enteras > 0 y no mayores a las existencias.
  * Precios y subtotales se calculan aquí, desde products (nunca desde el navegador).
Responsable: Limberth Arce Orúe
"""
from ..db import get_db


def count_items(user_id):
    """Total de unidades en el carrito del cliente (contador del menú)."""
    row = get_db().execute(
        """
        SELECT COALESCE(SUM(ci.quantity), 0) AS total
        FROM carts c JOIN cart_items ci ON ci.cart_id = c.id
        WHERE c.user_id = ?
        """,
        (user_id,),
    ).fetchone()
    return row["total"]


# ---------------------------------------------------------------------------
# POR COMPLETAR (Limberth)
#   get_or_create_cart_id(user_id)
#   add_item(user_id, product_id, quantity)      -> (ok, mensaje)
#   update_item(user_id, product_id, quantity)   -> (ok, mensaje)
#   remove_item(user_id, product_id)
#   get_lines(user_id)  -> productos, cantidades y subtotales desde products
#   get_total(user_id)
#   clear(db, cart_id)  (solo dentro de la transacción de compra)
# ---------------------------------------------------------------------------
