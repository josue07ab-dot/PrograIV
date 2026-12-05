"""
TecnoAccesorios - Controlador de contacto (público)
---------------------------------------------------
Rutas:
  GET  /contact   Formulario
  POST /contact   Valida, guarda en SQLite y redirige
La confirmación se muestra SOLO si contact_model.save() terminó bien.
Si falla la escritura: mensaje de error y el formulario conserva lo escrito.
Responsable: Josué Abarca Barahona
"""
from flask import Blueprint

from ._construction import under_construction

bp = Blueprint("contact", __name__)


@bp.route("/contact", methods=["GET", "POST"])
def contact():
    return under_construction("Contacto", "Josué Abarca Barahona", [
        "Formulario: name, email, subject, message (con csrf_token).",
        "Validar en el servidor: nombre 2-80, correo válido, asunto 3-120, mensaje 10-2000.",
        "Guardar con contact_model.save(); confirmar solo si se guardó.",
        "Redirigir después del POST con un mensaje flash de éxito.",
        "Conservar los estilos de la tienda (styles.css) y mostrar errores con ícono y texto.",
    ])
