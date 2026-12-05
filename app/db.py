"""
TecnoAccesorios - Conexión con SQLite
-------------------------------------
- Una conexión por solicitud (se guarda en g y se cierra al terminar).
- Activa la verificación de claves foráneas en CADA conexión.
- Las filas se pueden leer por nombre de columna: row["name"].
- Registra la función normalize() para buscar sin tildes ni mayúsculas.

Reglas para todos los modelos:
  * Siempre consultas con parámetros:  db.execute("... WHERE id = ?", (id,))
  * NUNCA concatenar texto del usuario dentro del SQL.
Responsable: Limberth Arce Orúe
"""
import sqlite3
import unicodedata
from contextlib import contextmanager

import click
from flask import current_app, g


def normalize_text(text):
    """"Audífonos" -> "audifonos" (sin tildes y en minúscula)."""
    if text is None:
        return ""
    text = unicodedata.normalize("NFD", str(text))
    text = "".join(ch for ch in text if unicodedata.category(ch) != "Mn")
    return text.lower().strip()


def connect(path):
    """Abre una conexión configurada (se usa también en los scripts)."""
    conn = sqlite3.connect(path, detect_types=sqlite3.PARSE_DECLTYPES, timeout=10)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    conn.create_function("normalize", 1, normalize_text, deterministic=True)
    return conn


def get_db():
    """Devuelve la conexión de la solicitud actual (la crea si no existe)."""
    if "db" not in g:
        g.db = connect(current_app.config["DATABASE"])
    return g.db


def close_db(_error=None):
    db = g.pop("db", None)
    if db is not None:
        db.close()


@contextmanager
def transaction():
    """
    Transacción explícita: todo lo que se ejecute dentro se confirma junto
    (COMMIT) o se revierte junto (ROLLBACK) si ocurre cualquier error.

        with transaction() as db:
            db.execute("INSERT ...", (...))
            db.execute("UPDATE ...", (...))

    BEGIN IMMEDIATE reserva la escritura desde el inicio: si dos clientes
    intentan comprar la última unidad, el segundo espera y luego ve el
    stock ya descontado.
    """
    db = get_db()
    if db.in_transaction:          # cierra cualquier escritura pendiente antes de empezar
        db.commit()
    db.execute("BEGIN IMMEDIATE")
    try:
        yield db
        db.commit()
    except Exception:
        db.rollback()
        raise


def init_db():
    """Crea todas las tablas desde app/schema.sql (borra las existentes)."""
    db = get_db()
    with current_app.open_resource("schema.sql") as f:
        db.executescript(f.read().decode("utf-8"))


@click.command("init-db")
@click.option("--sin-datos", is_flag=True, help="Crea las tablas sin cargar productos.")
def init_db_command(sin_datos):
    """flask init-db : crea la base desde cero y carga los datos iniciales."""
    from scripts.seed_data import seed  # import tardío para evitar ciclos

    init_db()
    if not sin_datos:
        seed(get_db())
    click.echo("Base de datos creada en " + current_app.config["DATABASE"])


def init_app(app):
    app.teardown_appcontext(close_db)
    app.cli.add_command(init_db_command)
