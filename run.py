"""
TecnoAccesorios - Punto de entrada
----------------------------------
    python run.py                 inicia la tienda en http://127.0.0.1:5000
    flask --app run init-db       crea la base de datos con los datos iniciales
El modo de depuración solo se activa con FLASK_DEBUG=1 en .env (nunca al publicar).
"""
import os

from app import create_app

app = create_app()

if __name__ == "__main__":
    debug = os.environ.get("FLASK_DEBUG", "0") == "1"
    app.run(host="127.0.0.1", port=5000, debug=debug)
