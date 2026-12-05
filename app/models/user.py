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

# Columnas seguras: NUNCA incluir password_hash en lo que llega a las plantillas
_PUBLIC_COLUMNS = "id, name, email, role, active, created_at"


def normalize_email(email):
    return (email or "").strip().lower()


def get_by_id(user_id):
    """Usuario sin el hash de la contraseña (lo usa security.py en cada solicitud)."""
    return get_db().execute(
        f"SELECT {_PUBLIC_COLUMNS} FROM users WHERE id = ?", (user_id,)
    ).fetchone()


# ---------------------------------------------------------------------------
# POR COMPLETAR (Andrea)
#   create_customer(name, email, password) -> id     (role 'customer')
#   get_by_email_with_hash(email)                    (solo para verificar el acceso)
#   email_exists(email) -> bool
#   update_name(user_id, name)
#   update_password(user_id, new_password)
#   record_failed_attempt(email, ip) / count_recent_failures(email, ip, minutes)
#   clear_failed_attempts(email, ip)
#   list_customers()  y  set_active(user_id, active)   (los usa el panel admin)
# ---------------------------------------------------------------------------
