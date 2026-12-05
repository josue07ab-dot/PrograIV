"""
TecnoAccesorios - Modelo de pedidos
-----------------------------------
Los pedidos se CREAN solo en services/purchase_service.py, dentro de una
transacción; por eso insert_order() e insert_item() reciben la conexión `db`
de esa transacción.
Reglas:
  * order_items guarda el nombre y el precio del momento de la compra.
  * Un cliente solo puede leer SUS pedidos: las consultas de cliente
    filtran por id del pedido Y por user_id.
Funciones para los demás:
  * Bianka (Mi cuenta): list_for_customer(), get_for_customer(), get_items()
  * Josué (panel admin): list_all(), get_for_admin(), get_items()
Responsable: Limberth Arce Orúe
"""
from ..db import get_db

STATUS_LABELS = {
    "confirmed": "Confirmado",
    "shipped": "Enviado",
    "delivered": "Entregado",
    "cancelled": "Cancelado",
}


# ---------------------------------------------------------------------------
# Escritura (solo dentro de la transacción de compra)
# ---------------------------------------------------------------------------
def insert_order(db, user_id, data, total, checkout_token):
    cur = db.execute(
        """
        INSERT INTO orders (user_id, customer_name, email, phone, address, total, checkout_token)
        VALUES (?, ?, ?, ?, ?, ?, ?)
        """,
        (user_id, data["name"], data["email"], data["phone"], data["address"], total, checkout_token),
    )
    return cur.lastrowid


def insert_item(db, order_id, product_id, product_name, unit_price, quantity):
    db.execute(
        """
        INSERT INTO order_items (order_id, product_id, product_name, unit_price, quantity, subtotal)
        VALUES (?, ?, ?, ?, ?, ?)
        """,
        (order_id, product_id, product_name, unit_price, quantity, unit_price * quantity),
    )


def get_by_checkout_token(db, checkout_token):
    return db.execute(
        "SELECT id, user_id FROM orders WHERE checkout_token = ?", (checkout_token,)
    ).fetchone()


# ---------------------------------------------------------------------------
# Consultas del cliente (siempre filtradas por su user_id)
# ---------------------------------------------------------------------------
def get_for_customer(order_id, user_id):
    """El pedido si pertenece a ese cliente; None si no existe o es de otro."""
    return get_db().execute(
        """
        SELECT id, user_id, customer_name, email, phone, address, status, total, created_at
        FROM orders WHERE id = ? AND user_id = ?
        """,
        (order_id, user_id),
    ).fetchone()


def list_for_customer(user_id):
    return get_db().execute(
        """
        SELECT o.id, o.status, o.total, o.created_at,
               (SELECT SUM(quantity) FROM order_items WHERE order_id = o.id) AS items
        FROM orders o WHERE o.user_id = ?
        ORDER BY o.id DESC
        """,
        (user_id,),
    ).fetchall()


def get_items(order_id):
    """Detalle del pedido con el nombre y precio que tenía al comprar."""
    return get_db().execute(
        """
        SELECT product_id, product_name, unit_price, quantity, subtotal
        FROM order_items WHERE order_id = ? ORDER BY id
        """,
        (order_id,),
    ).fetchall()


# ---------------------------------------------------------------------------
# Consultas del administrador (la ruta debe tener @role_required("admin"))
# ---------------------------------------------------------------------------
def list_all():
    return get_db().execute(
        """
        SELECT o.id, o.customer_name, o.email, o.status, o.total, o.created_at,
               u.name AS account_name,
               (SELECT SUM(quantity) FROM order_items WHERE order_id = o.id) AS items
        FROM orders o JOIN users u ON u.id = o.user_id
        ORDER BY o.id DESC
        """
    ).fetchall()


def get_for_admin(order_id):
    return get_db().execute(
        """
        SELECT o.*, u.name AS account_name, u.email AS account_email
        FROM orders o JOIN users u ON u.id = o.user_id
        WHERE o.id = ?
        """,
        (order_id,),
    ).fetchone()
