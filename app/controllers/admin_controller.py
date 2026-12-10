"""
TecnoAccesorios - Controlador del panel administrativo
------------------------------------------------------
TODAS las rutas exigen rol 'admin' (role_required). Un cliente recibe 403;
un visitante es enviado a Ingresar. Los POST también lo exigen.
Rutas:
  GET  /admin                              Resumen
  GET  /admin/products                     Inventario (activos e inactivos)
  GET  /admin/products/new  POST ...       Crear producto
  GET  /admin/products/<id>/edit  POST ... Editar producto y existencias
  POST /admin/products/<id>/toggle         Activar / desactivar (nunca borrar)
  GET  /admin/orders  y  /admin/orders/<id>
  GET  /admin/customers
  POST /admin/customers/<id>/toggle        Activar / desactivar cliente
  GET  /admin/messages                     Mensajes de contacto recibidos
El panel nunca muestra contraseñas ni hashes.
Responsable: Josué Abarca Barahona
"""
import re

from flask import Blueprint, abort, flash, redirect, render_template, request, url_for

from ..models import category as category_model
from ..models import contact as contact_model
from ..models import order as order_model
from ..models import product as product_model
from ..models import user as user_model
from ..security import role_required

bp = Blueprint("admin", __name__, url_prefix="/admin")

INT_RE = re.compile(r"[0-9]{1,9}")      # solo dígitos ASCII: sin signo, sin decimales
MAX_PRICE = 100_000_000                 # ₡100 millones
MAX_STOCK = 1_000_000
FIELDS = ("name", "description", "category_id", "price", "stock", "brand", "compatibility")


def _has_control_chars(text):
    return any(ord(ch) < 32 for ch in text)


def validate_product(form):
    """Valida en el servidor. Devuelve (datos, errores). Los datos numéricos van como int."""
    data = {f: form.get(f, "").strip() for f in FIELDS}
    errors = {}

    # Límites iguales a los CHECK de schema.sql
    limits = {"name": (2, 120, "El nombre debe tener de 2 a 120 caracteres."),
              "description": (1, 1000, "La descripción debe tener de 1 a 1000 caracteres."),
              "brand": (1, 60, "La marca debe tener de 1 a 60 caracteres."),
              "compatibility": (1, 300, "La compatibilidad debe tener de 1 a 300 caracteres.")}
    for field, (low, high, message) in limits.items():
        if not low <= len(data[field]) <= high:
            errors[field] = message
    for field in ("name", "brand", "compatibility"):
        if field not in errors and _has_control_chars(data[field]):
            errors[field] = "Contiene caracteres no permitidos."

    for field, maximum, label in (("price", MAX_PRICE, "El precio"),
                                  ("stock", MAX_STOCK, "Las existencias")):
        if not INT_RE.fullmatch(data[field]) or int(data[field]) > maximum:
            errors[field] = f"{label} debe ser un número entero entre 0 y {maximum:,}.".replace(",", " ")

    category = None
    if INT_RE.fullmatch(data["category_id"]):
        category = category_model.get_by_id(int(data["category_id"]))
    if category is None:
        errors["category_id"] = "Elegí una categoría de la lista."

    if not errors:
        data["price"] = int(data["price"])
        data["stock"] = int(data["stock"])
        data["category_id"] = category["id"]
    return data, errors


def _desired_state():
    """Lee el estado pedido ('1' activar, '0' desactivar). Cualquier otro valor es 400."""
    value = request.form.get("active", "")
    if value not in ("0", "1"):
        abort(400)
    return value == "1"


# ---------- Resumen ----------
@bp.get("")
@role_required("admin")
def dashboard():
    products = product_model.list_all_for_admin()
    customers = user_model.list_customers()
    return render_template(
        "admin/dashboard.html",
        active_products=sum(1 for p in products if p["active"]),
        inactive_products=sum(1 for p in products if not p["active"]),
        order_count=len(order_model.list_all()),
        customer_count=len(customers),
        inactive_customers=sum(1 for c in customers if not c["active"]),
        message_count=len(contact_model.list_all()),
    )


# ---------- Productos ----------
@bp.get("/products")
@role_required("admin")
def products():
    return render_template("admin/products.html", products=product_model.list_all_for_admin())


@bp.route("/products/new", methods=["GET", "POST"])
@role_required("admin")
def product_new():
    if request.method == "POST":
        data, errors = validate_product(request.form)
        if errors:
            flash(f"El formulario tiene {len(errors)} campo(s) por corregir.", "danger")
            return render_template("admin/product_form.html", product=None, form=data, errors=errors,
                                   categories=category_model.list_all()), 400
        product_model.create(data)
        flash("Producto creado.", "success")
        return redirect(url_for("admin.products"))

    empty = {f: "" for f in FIELDS}
    return render_template("admin/product_form.html", product=None, form=empty, errors={},
                           categories=category_model.list_all())


@bp.route("/products/<int:product_id>/edit", methods=["GET", "POST"])
@role_required("admin")
def product_edit(product_id):
    product = product_model.get_any(product_id)
    if product is None:
        abort(404)

    if request.method == "POST":
        data, errors = validate_product(request.form)
        if errors:
            flash(f"El formulario tiene {len(errors)} campo(s) por corregir.", "danger")
            return render_template("admin/product_form.html", product=product, form=data, errors=errors,
                                   categories=category_model.list_all()), 400
        product_model.update(product_id, data)
        flash("Producto actualizado.", "success")
        return redirect(url_for("admin.products"))

    form = {f: str(product[f]) for f in FIELDS}
    return render_template("admin/product_form.html", product=product, form=form, errors={},
                           categories=category_model.list_all())


@bp.post("/products/<int:product_id>/toggle")
@role_required("admin")
def product_toggle(product_id):
    active = _desired_state()
    if not product_model.set_active(product_id, active):
        abort(404)
    flash("Producto activado." if active else "Producto desactivado (sigue en la base, pero ya no se vende).",
          "success")
    return redirect(url_for("admin.products"))


# ---------- Pedidos ----------
@bp.get("/orders")
@role_required("admin")
def orders():
    return render_template("admin/orders.html", orders=order_model.list_all(),
                           status_labels=order_model.STATUS_LABELS)


@bp.get("/orders/<int:order_id>")
@role_required("admin")
def order_detail(order_id):
    order = order_model.get_for_admin(order_id)
    if order is None:
        abort(404)
    return render_template("admin/order_detail.html", order=order,
                           items=order_model.get_items(order_id),
                           status_label=order_model.STATUS_LABELS.get(order["status"], order["status"]))


# ---------- Clientes ----------
@bp.get("/customers")
@role_required("admin")
def customers():
    return render_template("admin/customers.html", customers=user_model.list_customers())


@bp.post("/customers/<int:user_id>/toggle")
@role_required("admin")
def customer_toggle(user_id):
    active = _desired_state()
    if not user_model.set_active(user_id, active):
        abort(404)   # no existe o no es un cliente (los administradores no se tocan aquí)
    flash("Cliente activado." if active else "Cliente desactivado: su sesión deja de servir.", "success")
    return redirect(url_for("admin.customers"))


# ---------- Mensajes de contacto ----------
@bp.get("/messages")
@role_required("admin")
def messages():
    return render_template("admin/messages.html", messages=contact_model.list_all())
