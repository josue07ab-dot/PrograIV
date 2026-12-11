"""
TecnoAccesorios - Usuario en sesión y control de acceso
-------------------------------------------------------
Lo usan TODOS los controladores:

    from app.security import login_required, role_required

    @bp.get("/cart")
    @role_required("customer")          # solo clientes
    def view_cart(): ...

    @bp.get("/admin/products")
    @role_required("admin")             # solo administradores
    def products(): ...

Reglas:
  * En la sesión (cookie) solo se guarda user_id. Nunca contraseñas ni hashes.
  * En cada solicitud se vuelve a leer el usuario desde SQLite y se verifica
    que siga ACTIVO: si el administrador lo desactiva, su sesión deja de servir.
  * Ocultar un botón NO es control de acceso: el permiso se revisa aquí.
Responsable: Limberth Arce Orúe (base) · Andrea Córdoba Sevilla (autenticación)
"""
import functools

from flask import abort, flash, g, redirect, request, session, url_for
from flask.sessions import SecureCookieSessionInterface

from .models import user as user_model


def load_logged_in_user():
    """Se ejecuta antes de cada solicitud: deja el usuario en g.user (o None)."""
    g.user = None
    user_id = session.get("user_id")
    if user_id is None:
        return
    user = user_model.get_by_id(user_id)
    if user is None or not user["active"]:
        # Cuenta borrada o desactivada: se cierra la sesión de inmediato
        session.clear()
        return
    g.user = user


def login_required(view):
    """Exige sesión iniciada. Un visitante es enviado a Ingresar."""
    @functools.wraps(view)
    def wrapped(*args, **kwargs):
        if g.user is None:
            flash("Iniciá sesión para continuar.", "info")
            return redirect(url_for("auth.login", next=request.full_path))
        return view(*args, **kwargs)
    return wrapped


def role_required(*roles):
    """Exige sesión y uno de los roles indicados ("customer" o "admin").
    Un usuario autenticado sin permiso recibe 403 (acceso denegado)."""
    def decorator(view):
        @functools.wraps(view)
        @login_required
        def wrapped(*args, **kwargs):
            if g.user["role"] not in roles:
                abort(403)
            return view(*args, **kwargs)
        return wrapped
    return decorator


class StoreSessionInterface(SecureCookieSessionInterface):
    """Igual que la sesión normal de Flask, pero las imágenes, CSS y JS no reescriben la cookie.

    Con SESSION_REFRESH_EACH_REQUEST, Flask vuelve a enviar la cookie en TODA respuesta.
    Si una imagen de la página anterior termina de cargar después de GET /checkout,
    su respuesta trae la cookie vieja y borra el checkout_token recién creado
    ("El formulario de compra venció"). Los archivos estáticos nunca cambian la
    sesión, así que no tienen por qué reescribirla.
    """

    def should_set_cookie(self, app, session):
        if request.endpoint == "static":
            return False
        return super().should_set_cookie(app, session)


def init_app(app):
    app.session_interface = StoreSessionInterface()
    app.before_request(load_logged_in_user)
