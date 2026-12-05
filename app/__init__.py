"""
TecnoAccesorios - Creación y configuración de la aplicación Flask
-----------------------------------------------------------------
Patrón "application factory": create_app() arma la aplicación,
registra la base de datos, la protección CSRF, los controladores
(Blueprints) y las páginas de error.
Responsable: Limberth Arce Orúe
"""
import os

from flask import Flask, render_template
from flask_wtf.csrf import CSRFError, CSRFProtect

from config import Config

csrf = CSRFProtect()


def create_app(config_class=Config):
    app = Flask(__name__, instance_relative_config=True)
    app.config.from_object(config_class)

    if not app.config.get("SECRET_KEY"):
        raise RuntimeError(
            "Falta SECRET_KEY. Copiá .env.example como .env y escribí una clave propia "
            "(ver README, paso 4)."
        )

    os.makedirs(os.path.dirname(app.config["DATABASE"]), exist_ok=True)

    # ---------- Base de datos, formatos y usuario en sesión ----------
    from . import db, security, utils
    db.init_app(app)
    utils.init_app(app)
    security.init_app(app)  # va ANTES de CSRF: las páginas de error ya conocen al usuario

    # ---------- Protección CSRF ----------
    csrf.init_app(app)      # todos los formularios POST necesitan {{ csrf_token() }}

    # ---------- Controladores (Blueprints) ----------
    from .controllers import (account_controller, admin_controller, auth_controller,
                              cart_controller, catalog_controller, contact_controller,
                              order_controller)
    app.register_blueprint(catalog_controller.bp)
    app.register_blueprint(auth_controller.bp)
    app.register_blueprint(account_controller.bp)
    app.register_blueprint(cart_controller.bp)
    app.register_blueprint(order_controller.bp)
    app.register_blueprint(contact_controller.bp)
    app.register_blueprint(admin_controller.bp)

    # ---------- Páginas de error ----------
    @app.errorhandler(403)
    def forbidden(_e):
        return render_template("errors/403.html"), 403

    @app.errorhandler(404)
    def not_found(_e):
        return render_template("errors/404.html"), 404

    @app.errorhandler(500)
    def server_error(_e):
        return render_template("errors/500.html"), 500

    @app.errorhandler(CSRFError)
    def csrf_error(_e):
        return render_template("errors/csrf.html"), 400

    return app
