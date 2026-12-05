"""
TecnoAccesorios - Formatos compartidos para las plantillas
----------------------------------------------------------
Filtros de Jinja2:
    {{ product.price | colones }}            -> ₡29 900
    {% set a = product.stock | availability %} -> a.label, a.css_class
Variables disponibles en TODAS las plantillas:
    cart_count  (artículos en el carrito del cliente en sesión)
    current_year
Responsable: Limberth Arce Orúe
"""
from datetime import date

from flask import g


def format_colones(amount):
    """29900 -> "₡29 900" (espacio que no se corta entre miles)."""
    try:
        value = int(amount)
    except (TypeError, ValueError):
        return "₡0"
    return "₡" + f"{value:,}".replace(",", " ")


def availability(stock):
    """Disponibilidad a partir de las existencias (mismas reglas del Avance 1)."""
    if stock is None or stock <= 0:
        return {"label": "Agotado", "css_class": "text-bg-secondary"}
    if stock <= 5:
        return {"label": "Últimas unidades", "css_class": "text-bg-warning"}
    return {"label": "Disponible", "css_class": "text-bg-success"}


def order_number(order_id):
    """12 -> "TA-000012" (número de pedido visible para el cliente)."""
    return f"TA-{int(order_id):06d}"


def init_app(app):
    app.add_template_filter(order_number, "order_number")
    app.add_template_filter(format_colones, "colones")
    app.add_template_filter(availability, "availability")

    @app.context_processor
    def inject_globals():
        from .models import cart as cart_model
        count = 0
        if getattr(g, "user", None) is not None and g.user["role"] == "customer":
            count = cart_model.count_items(g.user["id"])
        return {"cart_count": count, "current_year": date.today().year}
