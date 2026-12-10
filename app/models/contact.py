"""
TecnoAccesorios - Modelo de mensajes de contacto
------------------------------------------------
El controlador muestra la confirmación SOLO si save() terminó sin error.
Si la escritura falla, save() revierte y vuelve a lanzar sqlite3.Error.
Responsable: Josué Abarca Barahona
"""
import sqlite3

from ..db import get_db


def save(name, email, subject, message):
    """Guarda un mensaje y devuelve su id. Lanza sqlite3.Error si no se pudo guardar."""
    db = get_db()
    try:
        cur = db.execute(
            "INSERT INTO contact_messages (name, email, subject, message) VALUES (?, ?, ?, ?)",
            (name, email, subject, message),
        )
        db.commit()
        return cur.lastrowid
    except sqlite3.Error:
        db.rollback()
        raise


def list_all():
    """Mensajes recibidos, el más reciente primero (los lee el panel admin)."""
    return get_db().execute(
        "SELECT id, name, email, subject, message, created_at "
        "FROM contact_messages ORDER BY id DESC"
    ).fetchall()
