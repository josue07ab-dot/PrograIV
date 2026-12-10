"""
TecnoAccesorios - Modelo de usuarios
------------------------------------
Reglas del Avance 2:
  * Correo normalizado (minúscula, sin espacios) y único.
  * Contraseña de 15 a 128 caracteres; se guarda SOLO el hash:
        from werkzeug.security import generate_password_hash, check_password_hash
        generate_password_hash(password, method="scrypt")
    Nunca texto plano, cifrado reversible ni SHA-256 directo.
  * El registro público SIEMPRE crea role = 'customer' (se ignora cualquier
    rol que envíe el navegador).
  * El administrador desactiva clientes con active = 0 (no se borran).
Responsable: Andrea Córdoba Sevilla
"""
from ..db import get_db
from werkzeug.security import generate_password_hash, check_password_hash

# Columnas seguras: NUNCA incluir password_hash en lo que llega a las plantillas
_PUBLIC_COLUMNS = "id, name, email, role, active, created_at"


def normalize_email(email):
    return (email or "").strip().lower()


def get_by_id(user_id):
    """Usuario sin el hash de la contraseña (lo usa security.py en cada solicitud)."""
    return get_db().execute(
        f"SELECT {_PUBLIC_COLUMNS} FROM users WHERE id = ?", (user_id,)
    ).fetchone()


def email_exists(email):
    """True si ya hay una cuenta con ese correo (el correo se normaliza antes)."""
    row = get_db().execute(
        "SELECT 1 FROM users WHERE email = ?", (normalize_email(email),)
    ).fetchone()
    return row is not None


def create_customer(name, email, password):
    """Crea un cliente y devuelve su id.
    El rol es SIEMPRE 'customer': no se acepta ningún rol desde afuera.
    Solo se guarda el hash scrypt, nunca la contraseña."""
    db = get_db()
    cursor = db.execute(
        "INSERT INTO users (name, email, password_hash, role, active) "
        "VALUES (?, ?, ?, 'customer', 1)",
        (
            (name or "").strip(),
            normalize_email(email),
            generate_password_hash(password, method="scrypt"),
        ),
    )
    db.commit()
    return cursor.lastrowid


def get_by_email_with_hash(email):
    """Usuario CON password_hash. Solo para verificar el acceso en el login:
    nunca debe enviarse a una plantilla."""
    return get_db().execute(
        "SELECT id, name, email, role, active, password_hash "
        "FROM users WHERE email = ?",
        (normalize_email(email),),
    ).fetchone()


def verify_password(user_id, password):
    """True si la contraseña coincide con el hash guardado (para cambiar clave)."""
    row = get_db().execute(
        "SELECT password_hash FROM users WHERE id = ?", (user_id,)
    ).fetchone()
    return row is not None and check_password_hash(row["password_hash"], password)


def update_name(user_id, name):
    db = get_db()
    db.execute("UPDATE users SET name = ? WHERE id = ?", ((name or "").strip(), user_id))
    db.commit()


def update_password(user_id, new_password):
    """Guarda el hash scrypt de la nueva contraseña."""
    db = get_db()
    db.execute(
        "UPDATE users SET password_hash = ? WHERE id = ?",
        (generate_password_hash(new_password, method="scrypt"), user_id),
    )
    db.commit()





# ---------------------------------------------------------------------------
# BLOQUEO TEMPORAL DE ACCESO
# Los intentos fallidos se guardan en login_attempts (correo + IP).
# attempted_at usa hora local en el esquema, por eso las consultas también.
# ---------------------------------------------------------------------------
def record_failed_attempt(email, ip):
    """Registra un intento fallido de acceso para ese correo y esa IP."""
    db = get_db()
    db.execute(
        "INSERT INTO login_attempts (email, ip_address) VALUES (?, ?)",
        (normalize_email(email), ip or "desconocida"),
    )
    db.commit()


def count_recent_failures(email, ip, minutes):
    """Cuenta los intentos fallidos de los últimos 'minutes' minutos y
    devuelve el mayor entre los del correo y los de la IP, así el
    bloqueo funciona por correo y por IP."""
    window = f"-{int(minutes)} minutes"
    row = get_db().execute(
        """
        SELECT
          (SELECT COUNT(*) FROM login_attempts
            WHERE email = ? AND attempted_at >= datetime('now', 'localtime', ?)),
          (SELECT COUNT(*) FROM login_attempts
            WHERE ip_address = ? AND attempted_at >= datetime('now', 'localtime', ?))
        """,
        (normalize_email(email), window, ip or "desconocida", window),
    ).fetchone()
    return max(row[0], row[1])


def clear_failed_attempts(email):
    """Borra los intentos fallidos de ese correo después de un acceso correcto.
    No se borran los de la IP: así una cuenta propia no sirve para reiniciar
    el contador de una IP que está probando contraseñas ajenas."""
    db = get_db()
    db.execute(
        "DELETE FROM login_attempts WHERE email = ?", (normalize_email(email),)
    )
    db.commit()


# ---------------------------------------------------------------------------
# PANEL ADMINISTRATIVO (Josué)
# Solo clientes: el administrador no se puede desactivar desde el panel.
# Nunca se selecciona password_hash.
# ---------------------------------------------------------------------------
def list_customers():
    """Todos los clientes con su estado (sin contraseña ni hash)."""
    return get_db().execute(
        "SELECT id, name, email, active, created_at FROM users "
        "WHERE role = 'customer' ORDER BY id DESC"
    ).fetchall()


def set_active(user_id, active):
    """Activa (1) o desactiva (0) a un CLIENTE. Devuelve False si no existe o no es cliente."""
    db = get_db()
    cur = db.execute(
        "UPDATE users SET active = ? WHERE id = ? AND role = 'customer'",
        (1 if active else 0, user_id),
    )
    db.commit()
    return cur.rowcount == 1
