"""
Configuración común de las pruebas (pytest).
Cada prueba usa una base de datos temporal nueva con los datos iniciales,
así nunca se toca instance/tienda.sqlite3.
Ejecutar:  python -m pytest
"""
import os
import tempfile

import pytest
from werkzeug.security import generate_password_hash

from app import create_app
from app.db import get_db, init_db
from config import TestConfig
from scripts.seed_data import seed


@pytest.fixture
def app():
    fd, path = tempfile.mkstemp(suffix=".sqlite3")
    os.close(fd)

    class _Config(TestConfig):
        DATABASE = path

    app = create_app(_Config)
    with app.app_context():
        init_db()
        seed(get_db())
    yield app
    os.unlink(path)


@pytest.fixture
def client(app):
    return app.test_client()


def make_user(app, email, role="customer", active=1, name="Cliente de prueba"):
    """Crea un usuario de prueba directamente en la base (datos ficticios)."""
    with app.app_context():
        db = get_db()
        cur = db.execute(
            "INSERT INTO users (name, email, password_hash, role, active) VALUES (?, ?, ?, ?, ?)",
            (name, email, generate_password_hash("frase de prueba muy larga", method="scrypt"), role, active),
        )
        db.commit()
        return cur.lastrowid


def login_as(client, user_id):
    """Simula una sesión iniciada sin pasar por el formulario (para probar permisos)."""
    with client.session_transaction() as sess:
        sess["user_id"] = user_id
