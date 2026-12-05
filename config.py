"""
TecnoAccesorios - Configuración de la aplicación
-------------------------------------------------
Los valores secretos (SECRET_KEY) se leen del archivo .env, que NO se sube
a GitHub. Copiar .env.example como .env y poner una clave propia.
Responsable: Limberth Arce Orúe
"""
import os
from datetime import timedelta

from dotenv import load_dotenv

BASE_DIR = os.path.abspath(os.path.dirname(__file__))
load_dotenv(os.path.join(BASE_DIR, ".env"))


def _env_bool(name, default=False):
    """Lee una variable de entorno como verdadero/falso ("1", "true", "si")."""
    value = os.environ.get(name)
    if value is None:
        return default
    return value.strip().lower() in ("1", "true", "yes", "si", "sí")


class Config:
    # Clave de sesión: obligatoria y fuera del código publicado
    SECRET_KEY = os.environ.get("SECRET_KEY")

    # Base de datos en instance/ (carpeta que no se publica)
    DATABASE = os.environ.get("DATABASE") or os.path.join(BASE_DIR, "instance", "tienda.sqlite3")

    # ---------- Sesión ----------
    # Caduca tras 30 minutos de inactividad: la sesión es "permanente" y se
    # renueva en cada solicitud (SESSION_REFRESH_EACH_REQUEST).
    PERMANENT_SESSION_LIFETIME = timedelta(minutes=30)
    SESSION_REFRESH_EACH_REQUEST = True
    SESSION_COOKIE_HTTPONLY = True          # JavaScript no puede leer la cookie
    SESSION_COOKIE_SAMESITE = "Lax"         # Protección básica contra CSRF entre sitios
    # Local (HTTP): False. Publicado con HTTPS: poner SESSION_COOKIE_SECURE=1 en .env
    SESSION_COOKIE_SECURE = _env_bool("SESSION_COOKIE_SECURE", False)

    # ---------- CSRF (Flask-WTF) ----------
    WTF_CSRF_ENABLED = True
    WTF_CSRF_TIME_LIMIT = None              # el token dura lo mismo que la sesión

    # ---------- Bloqueo de intentos de acceso (lo usa auth) ----------
    LOGIN_MAX_ATTEMPTS = int(os.environ.get("LOGIN_MAX_ATTEMPTS", 5))
    LOGIN_LOCK_MINUTES = int(os.environ.get("LOGIN_LOCK_MINUTES", 15))

    # Límite de tamaño de las solicitudes (evita envíos enormes)
    MAX_CONTENT_LENGTH = 2 * 1024 * 1024


class TestConfig(Config):
    """Configuración para las pruebas automáticas (pytest)."""
    TESTING = True
    SECRET_KEY = "clave-solo-para-pruebas"
    WTF_CSRF_ENABLED = False
