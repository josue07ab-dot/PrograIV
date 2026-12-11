"""
TecnoAccesorios - Modelo de productos
-------------------------------------
EJEMPLO DE REFERENCIA para los demás modelos:
  * Cada función hace UNA operación sobre SQLite y devuelve filas o un valor.
  * Siempre con parámetros "?" (nunca concatenar lo que escribe el usuario).
  * No decide permisos ni genera HTML: eso es del controlador y la plantilla.

La tienda pública solo muestra productos activos (active = 1).
Un producto que ya está en pedidos no se borra: se desactiva.
Responsable: Bianka Martínez Gamboa (catálogo) · Josué Abarca Barahona (gestión admin)
"""
from ..db import get_db

# Columnas que devuelve el catálogo (se reutiliza en varias consultas)
_SELECT = """
    SELECT p.id, p.name, p.description, p.price, p.image, p.stock,
           p.brand, p.compatibility, p.featured, p.illustrative, p.active,
           c.id AS category_id, c.slug AS category_slug, c.name AS category_name
    FROM products p
    JOIN categories c ON c.id = p.category_id
"""

MAX_QUERY_LENGTH = 60


def search(query="", category_slug=""):
    """Productos activos filtrados por nombre (sin tildes ni mayúsculas)
    y por categoría. Ambos filtros son opcionales."""
    sql = _SELECT + " WHERE p.active = 1"
    params = []

    query = (query or "").strip()[:MAX_QUERY_LENGTH]
    if query:
        # normalize() quita tildes y pasa a minúscula (registrada en db.py).
        # El texto del usuario va como PARÁMETRO, nunca dentro del SQL.
        sql += " AND normalize(p.name) LIKE '%' || normalize(?) || '%'"
        params.append(query)

    if category_slug:
        sql += " AND c.slug = ?"
        params.append(category_slug)

    sql += " ORDER BY c.id, p.id"
    return get_db().execute(sql, params).fetchall()


def list_featured(limit=4):
    return get_db().execute(
        _SELECT + " WHERE p.active = 1 AND p.featured = 1 ORDER BY p.id LIMIT ?", (limit,)
    ).fetchall()


def get_active(product_id):
    """Un producto visible en la tienda, o None si no existe o está inactivo."""
    return get_db().execute(
        _SELECT + " WHERE p.id = ? AND p.active = 1", (product_id,)
    ).fetchone()


def get_any(product_id):
    """Un producto aunque esté inactivo (para el panel administrativo)."""
    return get_db().execute(_SELECT + " WHERE p.id = ?", (product_id,)).fetchone()


def list_related(product_id, category_id, limit=3):
    return get_db().execute(
        _SELECT + " WHERE p.active = 1 AND p.category_id = ? AND p.id <> ? ORDER BY p.id LIMIT ?",
        (category_id, product_id, limit),
    ).fetchall()


def list_images(product_id):
    """Fotos del producto con su crédito (autor y enlace), en orden."""
    return get_db().execute(
        "SELECT path, author, source_url, position FROM product_images "
        "WHERE product_id = ? ORDER BY position",
        (product_id,),
    ).fetchall()


def list_credits():
    """Créditos de todas las fotos de productos activos (pie del catálogo)."""
    return get_db().execute(
        """
        SELECT p.id, p.name, p.illustrative, i.author, i.source_url
        FROM product_images i
        JOIN products p ON p.id = i.product_id
        WHERE p.active = 1
        ORDER BY p.id, i.position
        """
    ).fetchall()


# ---------------------------------------------------------------------------
# GESTIÓN ADMINISTRATIVA  (Josué)
# Reglas: precio y existencias enteros >= 0; categoría existente;
#         no se borran productos: se desactivan con set_active(id, 0).
# La validación está en el controlador; aquí solo se escribe en SQLite.
# ---------------------------------------------------------------------------
def list_all_for_admin():
    """Todos los productos, activos e inactivos."""
    return get_db().execute(_SELECT + " ORDER BY p.active DESC, p.id DESC").fetchall()


def create(data):
    """Crea un producto activo (la foto queda con la imagen por defecto). Devuelve su id."""
    db = get_db()
    cur = db.execute(
        """
        INSERT INTO products (category_id, name, description, price, stock, brand, compatibility)
        VALUES (?, ?, ?, ?, ?, ?, ?)
        """,
        (data["category_id"], data["name"], data["description"], data["price"],
         data["stock"], data["brand"], data["compatibility"]),
    )
    db.commit()
    return cur.lastrowid


def update(product_id, data):
    """Actualiza los datos editables. Devuelve False si el producto no existe."""
    db = get_db()
    cur = db.execute(
        """
        UPDATE products
        SET category_id = ?, name = ?, description = ?, price = ?, stock = ?,
            brand = ?, compatibility = ?
        WHERE id = ?
        """,
        (data["category_id"], data["name"], data["description"], data["price"],
         data["stock"], data["brand"], data["compatibility"], product_id),
    )
    db.commit()
    return cur.rowcount == 1


def set_active(product_id, active):
    """Activa (1) o desactiva (0). Nunca se borra: puede estar en pedidos."""
    db = get_db()
    cur = db.execute("UPDATE products SET active = ? WHERE id = ?",
                     (1 if active else 0, product_id))
    db.commit()
    return cur.rowcount == 1
