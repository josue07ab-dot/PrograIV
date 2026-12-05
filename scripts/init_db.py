"""
TecnoAccesorios - Crear la base de datos desde cero
---------------------------------------------------
Uso (desde la carpeta del proyecto, con el entorno virtual activo):
    python -m scripts.init_db            crea las tablas y carga los 12 productos
    python -m scripts.init_db --sin-datos solo crea las tablas

ATENCIÓN: borra la base existente (instance/tienda.sqlite3) y la vuelve a crear.
Equivale a:  flask --app run init-db
Responsable: Limberth Arce Orúe
"""
import sys

from app import create_app
from app.db import get_db, init_db
from scripts.seed_data import seed


def main():
    app = create_app()
    with app.app_context():
        init_db()
        if "--sin-datos" not in sys.argv:
            seed(get_db())
        db = get_db()
        products = db.execute("SELECT COUNT(*) FROM products").fetchone()[0]
        categories = db.execute("SELECT COUNT(*) FROM categories").fetchone()[0]
        print(f"Base creada en {app.config['DATABASE']}")
        print(f"  {categories} categorías y {products} productos cargados.")
        print("Siguiente paso: crear el administrador con  python -m scripts.create_admin")


if __name__ == "__main__":
    main()
