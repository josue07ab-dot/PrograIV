"""
TecnoAccesorios - Modelo de categorías
--------------------------------------
Solo consultas parametrizadas. Las categorías se crean con el script
de datos iniciales (scripts/seed_data.py).
Responsable: Bianka Martínez Gamboa
"""
from ..db import get_db


def list_all():
    """Todas las categorías, con la cantidad de productos ACTIVOS de cada una."""
    return get_db().execute(
        """
        SELECT c.id, c.slug, c.name, c.image,
               COUNT(p.id) AS product_count
        FROM categories c
        LEFT JOIN products p ON p.category_id = c.id AND p.active = 1
        GROUP BY c.id
        ORDER BY c.id
        """
    ).fetchall()


def get_by_slug(slug):
    return get_db().execute(
        "SELECT id, slug, name, image FROM categories WHERE slug = ?", (slug,)
    ).fetchone()


def get_by_id(category_id):
    return get_db().execute(
        "SELECT id, slug, name, image FROM categories WHERE id = ?", (category_id,)
    ).fetchone()
