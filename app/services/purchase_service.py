"""
TecnoAccesorios - Servicio de compra (transacción única)
--------------------------------------------------------
place_order() hace TODO dentro de una sola transacción (app/db.py):
  1. Si ya existe un pedido con ese checkout_token, lo devuelve (no duplica).
  2. Lee el carrito del cliente; si está vacío, rechaza.
  3. Vuelve a leer precio, estado y existencias de cada producto en SQLite.
  4. Si un producto está inactivo o no alcanza el stock: PurchaseError -> ROLLBACK
     y el carrito queda intacto.
  5. Inserta el pedido con el total calculado aquí (nunca el del navegador).
  6. Inserta el detalle con nombre y precio del momento.
  7. Descuenta existencias con una condición "stock >= cantidad".
  8. Vacía el carrito.
Todo se confirma junto (COMMIT) o no se guarda nada (ROLLBACK).

La transacción empieza con BEGIN IMMEDIATE: si dos clientes compran la última
unidad al mismo tiempo, SQLite atiende uno y luego el otro; el segundo ve
el stock en 0 y su compra se rechaza.
Responsable: Limberth Arce Orúe
"""
from ..db import transaction
from ..models import cart as cart_model
from ..models import order as order_model


class PurchaseError(Exception):
    """La compra no se pudo completar (mensaje para el cliente)."""


def place_order(user_id, data, checkout_token):
    """Crea el pedido y devuelve su id. Lanza PurchaseError si no se puede."""
    with transaction() as db:
        # 1. Mismo envío repetido (doble clic, reenvío): devolver el pedido ya creado
        existing = order_model.get_by_checkout_token(db, checkout_token)
        if existing is not None:
            if existing["user_id"] != user_id:
                raise PurchaseError("No se pudo procesar la compra. Recargá la página e intentá de nuevo.")
            return existing["id"]

        # 2-3. Carrito con precios y existencias ACTUALES
        lines = db.execute(
            """
            SELECT p.id AS product_id, p.name, p.price, p.stock, p.active, ci.quantity
            FROM carts c
            JOIN cart_items ci ON ci.cart_id = c.id
            JOIN products p ON p.id = ci.product_id
            WHERE c.user_id = ?
            ORDER BY ci.id
            """,
            (user_id,),
        ).fetchall()
        if not lines:
            raise PurchaseError("Tu carrito está vacío; no se puede finalizar la compra.")

        # 4. Validar todo ANTES de escribir
        for line in lines:
            if not line["active"]:
                raise PurchaseError(f"“{line['name']}” ya no está disponible. Eliminalo del carrito.")
            if line["quantity"] > line["stock"]:
                raise PurchaseError(
                    f"No hay suficientes existencias de “{line['name']}”: quedan {line['stock']} "
                    f"y tu carrito tiene {line['quantity']}. Ajustá la cantidad."
                )

        # 5. Pedido con el total calculado en el servidor
        total = sum(line["price"] * line["quantity"] for line in lines)
        order_id = order_model.insert_order(db, user_id, data, total, checkout_token)

        for line in lines:
            # 6. Detalle con nombre y precio del momento de la compra
            order_model.insert_item(db, order_id, line["product_id"], line["name"],
                                    line["price"], line["quantity"])
            # 7. Descontar existencias solo si todavía alcanzan
            cur = db.execute(
                "UPDATE products SET stock = stock - ? WHERE id = ? AND stock >= ?",
                (line["quantity"], line["product_id"], line["quantity"]),
            )
            if cur.rowcount != 1:
                raise PurchaseError(f"Las existencias de “{line['name']}” cambiaron. Revisá tu carrito.")

        # 8. Vaciar el carrito solo cuando todo lo anterior funcionó
        cart_model.clear_in_transaction(db, user_id)
        return order_id
