"""
TecnoAccesorios - Controlador del panel administrativo
------------------------------------------------------
TODAS las rutas exigen rol 'admin' (role_required). Un cliente recibe 403;
un visitante es enviado a Ingresar. Los POST también lo exigen.
Rutas previstas:
  GET  /admin                              Resumen
  GET  /admin/products                     Inventario (activos e inactivos)
  GET  /admin/products/new  POST ...       Crear producto
  GET  /admin/products/<id>/edit  POST ... Editar producto y existencias
  POST /admin/products/<id>/toggle         Activar / desactivar
  GET  /admin/orders  y  /admin/orders/<id>
  GET  /admin/customers
  POST /admin/customers/<id>/toggle        Activar / desactivar cliente
El panel nunca muestra contraseñas ni hashes.
Responsable: Josué Abarca Barahona
"""
from flask import Blueprint

from ..security import role_required
from ._construction import under_construction

bp = Blueprint("admin", __name__, url_prefix="/admin")


@bp.get("")
@role_required("admin")
def dashboard():
    return under_construction("Panel administrativo", "Josué Abarca Barahona", [
        "Productos: listar activos e inactivos, crear, editar precio y existencias, activar o desactivar.",
        "Validar en el servidor: precio y existencias enteros >= 0, categoría existente, textos con límite.",
        "Pedidos: listado y detalle de todos los pedidos.",
        "Clientes: listado con estado y botón para activar o desactivar (POST con csrf_token).",
        "Nunca mostrar contraseñas ni hashes.",
    ])
