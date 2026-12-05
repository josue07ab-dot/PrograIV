"""
TecnoAccesorios - Modelo del carrito persistente
------------------------------------------------
Cada cliente tiene UN carrito (carts.user_id es único) guardado en SQLite,
así lo recupera al volver a ingresar, incluso desde otro navegador.
Reglas:
  * Agregar un producto repetido ACUMULA la cantidad (cart_items es único
    por carrito y producto).
  * Cantidades enteras > 0 y no mayores a las existencias.
  * Solo productos activos.
  * Precios y subtotales se calculan aquí, desde products (nunca desde el navegador).
  * El carrito SIEMPRE se busca por el usuario en sesión: nunca por un id
    de carrito enviado por el navegador.
Responsable: Limberth Arce Orúe
"""
from ..db import get_db, transaction

MAX_QUANTITY = 999  # límite de seguridad para una línea


class CartError(Exception):
    """Operación rechazada por una regla del carrito (mensaje para el cliente)."""


def parse_quantity(raw):
    """Convierte lo que escribió el cliente en un entero válido o None.
    Rechaza vacío, decimales, negativos, cero, letras y valores enormes."""
    text = str(raw if raw is not None else "").strip()
    if not text.isdigit():
        return None
    value = int(text)
    if value < 1 or value > MAX_QUANTITY:
        return None
    return value


# ---------------------------------------------------------------------------
# Consultas
# ---------------------------------------------------------------------------
def get_cart_id(db, user_id, create=False):
    row = db.execute("SELECT id FROM carts WHERE user_id = ?", (user_id,)).fetchone()
    if row:
        return row["id"]
    if not create:
        return None
    return db.execute("INSERT INTO carts (user_id) VALUES (?)", (user_id,)).lastrowid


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


def get_quantity(user_id, product_id):
    row = get_db().execute(
        """
        SELECT ci.quantity FROM carts c JOIN cart_items ci ON ci.cart_id = c.id
        WHERE c.user_id = ? AND ci.product_id = ?
        """,
        (user_id, product_id),
    ).fetchone()
    return row["quantity"] if row else 0


def get_summary(user_id):
    """Líneas del carrito con precio y subtotal calculados desde SQLite.

    Devuelve un diccionario:
      lines         lista de líneas (producto, cantidad, subtotal y problema si lo hay)
      total         suma de subtotales en colones
      items         unidades totales
      has_problems  True si algún producto se desactivó o ya no alcanza el stock
    """
    rows = get_db().execute(
        """
        SELECT p.id AS product_id, p.name, p.brand, p.image, p.price, p.stock, p.active,
               ci.quantity
        FROM carts c
        JOIN cart_items ci ON ci.cart_id = c.id
        JOIN products p ON p.id = ci.product_id
        WHERE c.user_id = ?
        ORDER BY ci.id
        """,
        (user_id,),
    ).fetchall()

    lines = []
    for row in rows:
        line = dict(row)
        line["subtotal"] = row["price"] * row["quantity"]
        if not row["active"]:
            line["problem"] = "Este producto ya no está disponible. Eliminalo para continuar."
        elif row["stock"] <= 0:
            line["problem"] = "Producto agotado. Eliminalo para continuar."
        elif row["quantity"] > row["stock"]:
            line["problem"] = f"Solo quedan {row['stock']} unidad(es). Bajá la cantidad para continuar."
        else:
            line["problem"] = None
        lines.append(line)

    return {
        "lines": lines,
        "total": sum(line["subtotal"] for line in lines),
        "items": sum(line["quantity"] for line in lines),
        "has_problems": any(line["problem"] for line in lines),
    }


# ---------------------------------------------------------------------------
# Operaciones (cada una en su propia transacción)
# ---------------------------------------------------------------------------
def _active_product(db, product_id):
    product = db.execute(
        "SELECT id, name, stock, active FROM products WHERE id = ?", (product_id,)
    ).fetchone()
    if product is None or not product["active"]:
        raise CartError("El producto no existe o ya no está disponible.")
    return product


def add_item(user_id, product_id, quantity):
    """Agrega o ACUMULA. Devuelve el nombre del producto. Lanza CartError si no se puede."""
    with transaction() as db:
        product = _active_product(db, product_id)
        cart_id = get_cart_id(db, user_id, create=True)
        current = db.execute(
            "SELECT quantity FROM cart_items WHERE cart_id = ? AND product_id = ?",
            (cart_id, product_id),
        ).fetchone()
        new_quantity = (current["quantity"] if current else 0) + quantity

        if product["stock"] <= 0:
            raise CartError(f"“{product['name']}” está agotado.")
        if new_quantity > product["stock"]:
            already = f" (ya tenés {current['quantity']} en el carrito)" if current else ""
            raise CartError(
                f"Solo hay {product['stock']} unidad(es) disponibles de “{product['name']}”{already}."
            )

        db.execute(
            """
            INSERT INTO cart_items (cart_id, product_id, quantity) VALUES (?, ?, ?)
            ON CONFLICT (cart_id, product_id) DO UPDATE SET quantity = excluded.quantity
            """,
            (cart_id, product_id, new_quantity),
        )
        return product["name"]


def set_quantity(user_id, product_id, quantity):
    """Cambia la cantidad de una línea existente. Lanza CartError si no se puede."""
    with transaction() as db:
        cart_id = get_cart_id(db, user_id)
        line = None
        if cart_id:
            line = db.execute(
                "SELECT id FROM cart_items WHERE cart_id = ? AND product_id = ?",
                (cart_id, product_id),
            ).fetchone()
        if line is None:
            raise CartError("Ese producto ya no está en tu carrito.")

        product = _active_product(db, product_id)
        if quantity > product["stock"]:
            raise CartError(f"Solo hay {product['stock']} unidad(es) disponibles de “{product['name']}”.")

        db.execute("UPDATE cart_items SET quantity = ? WHERE id = ?", (quantity, line["id"]))
        return product["name"]


def remove_item(user_id, product_id):
    """Quita una línea. Devuelve True si existía."""
    with transaction() as db:
        cart_id = get_cart_id(db, user_id)
        if not cart_id:
            return False
        cur = db.execute(
            "DELETE FROM cart_items WHERE cart_id = ? AND product_id = ?", (cart_id, product_id)
        )
        return cur.rowcount > 0


def clear(user_id):
    """Vacía el carrito (botón Vaciar)."""
    with transaction() as db:
        clear_in_transaction(db, user_id)


def clear_in_transaction(db, user_id):
    """Vacía el carrito usando una transacción ya abierta (la usa la compra)."""
    cart_id = get_cart_id(db, user_id)
    if cart_id:
        db.execute("DELETE FROM cart_items WHERE cart_id = ?", (cart_id,))
