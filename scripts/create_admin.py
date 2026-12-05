"""
TecnoAccesorios - Crear la primera cuenta de administrador
----------------------------------------------------------
No hay credenciales predeterminadas: la contraseña se escribe al ejecutar
el comando (no se ve en pantalla) o se lee de la variable ADMIN_PASSWORD.

Uso:
    python -m scripts.create_admin --name "Administrador" --email admin@tecnoaccesorios.cr

Reglas: correo único y normalizado; contraseña de 15 a 128 caracteres;
se guarda solo el hash scrypt (Werkzeug). La contraseña nunca se imprime.
Responsable: Andrea Córdoba Sevilla
"""
import argparse
import getpass
import os
import re
import sys

from werkzeug.security import generate_password_hash

from app import create_app
from app.db import get_db

EMAIL_RE = re.compile(r"^[^\s@]+@[^\s@]+\.[^\s@]{2,}$")


def read_password():
    password = os.environ.get("ADMIN_PASSWORD")
    if password:
        return password
    password = getpass.getpass("Contraseña del administrador (15 a 128 caracteres): ")
    confirm = getpass.getpass("Repetí la contraseña: ")
    if password != confirm:
        sys.exit("Las contraseñas no coinciden. No se creó la cuenta.")
    return password


def main():
    parser = argparse.ArgumentParser(description="Crea una cuenta de administrador.")
    parser.add_argument("--name", required=True)
    parser.add_argument("--email", required=True)
    args = parser.parse_args()

    name = args.name.strip()
    email = args.email.strip().lower()
    if not 2 <= len(name) <= 80:
        sys.exit("El nombre debe tener de 2 a 80 caracteres.")
    if not EMAIL_RE.match(email) or len(email) > 120:
        sys.exit("El correo no tiene un formato válido.")

    password = read_password()
    if not 15 <= len(password) <= 128:
        sys.exit("La contraseña debe tener de 15 a 128 caracteres.")

    app = create_app()
    with app.app_context():
        db = get_db()
        if db.execute("SELECT 1 FROM users WHERE email = ?", (email,)).fetchone():
            sys.exit("Ya existe una cuenta con ese correo.")
        db.execute(
            "INSERT INTO users (name, email, password_hash, role) VALUES (?, ?, ?, 'admin')",
            (name, email, generate_password_hash(password, method="scrypt")),
        )
        db.commit()
    print(f"Administrador creado: {email}")


if __name__ == "__main__":
    main()
