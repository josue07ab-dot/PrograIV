"""
TecnoAccesorios - Controlador del catálogo (público)
----------------------------------------------------
EJEMPLO DE REFERENCIA para los demás controladores:
  1. Recibe la solicitud (GET para consultar).
  2. Valida y limpia lo que viene en la URL.
  3. Pide los datos al MODELO (nunca escribe SQL aquí).
  4. Devuelve una VISTA (plantilla Jinja2) o un error.

Rutas:
  GET /                       Inicio
  GET /catalog?q=&category=   Catálogo con búsqueda y filtro
  GET /product/<id>           Detalle (404 si no existe o está inactivo)
Responsable: Bianka Martínez Gamboa
"""
from flask import Blueprint, abort, render_template, request

from ..models import category as category_model
from ..models import product as product_model

bp = Blueprint("catalog", __name__)


@bp.get("/")
def home():
    return render_template(
        "home.html",
        categories=category_model.list_all(),
        featured=product_model.list_featured(),
    )


@bp.get("/catalog")
def catalog():
    query = request.args.get("q", "", type=str).strip()[:product_model.MAX_QUERY_LENGTH]
    category_slug = request.args.get("category", "", type=str).strip()

    # Una categoría que no existe se ignora (se muestran todas)
    selected = category_model.get_by_slug(category_slug) if category_slug else None
    if selected is None:
        category_slug = ""

    products = product_model.search(query, category_slug)
    return render_template(
        "catalog/list.html",
        products=products,
        categories=category_model.list_all(),
        query=query,
        selected_category=selected,
        credits=product_model.list_credits(),
    )


@bp.get("/product/<int:product_id>")
def detail(product_id):
    product = product_model.get_active(product_id)
    if product is None:
        abort(404)  # producto inexistente o desactivado
    return render_template(
        "catalog/detail.html",
        product=product,
        images=product_model.list_images(product_id),
        related=product_model.list_related(product_id, product["category_id"]),
    )
