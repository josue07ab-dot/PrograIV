"""
Pruebas del catálogo dinámico (SQLite + Jinja2).
Responsable: Bianka Martínez Gamboa
"""
from app.db import get_db


def test_base_tiene_12_productos_y_3_categorias(app):
    with app.app_context():
        db = get_db()
        assert db.execute("SELECT COUNT(*) FROM products").fetchone()[0] == 12
        assert db.execute("SELECT COUNT(*) FROM categories").fetchone()[0] == 3


def test_claves_foraneas_activas_en_cada_conexion(app):
    with app.app_context():
        assert get_db().execute("PRAGMA foreign_keys").fetchone()[0] == 1


def test_inicio_muestra_categorias_y_destacados(client):
    html = client.get("/").get_data(as_text=True)
    assert "Comprá por categoría" in html
    assert "Carga y energía" in html
    assert html.count('class="card h-100 product-card"') == 4


def test_catalogo_completo(client):
    html = client.get("/catalog").get_data(as_text=True)
    assert "Se encontraron 12 productos." in html


def test_busqueda_sin_tildes_ni_mayusculas(client):
    html = client.get("/catalog?q=AUDIFONOS").get_data(as_text=True)
    assert "Se encontraron 2 productos." in html


def test_filtro_por_categoria(client):
    html = client.get("/catalog?category=peripherals").get_data(as_text=True)
    assert "Se encontraron 4 productos." in html


def test_busqueda_y_categoria_combinadas(client):
    html = client.get("/catalog?q=cargador&category=charging").get_data(as_text=True)
    assert "Se encontró 1 producto." in html
    assert "Cargador de pared 67 W USB-C" in html


def test_busqueda_sin_resultados_muestra_aviso(client):
    html = client.get("/catalog?q=xyz").get_data(as_text=True)
    assert "No hay productos que coincidan" in html


def test_texto_malicioso_no_rompe_la_consulta_ni_se_ejecuta(client):
    response = client.get("/catalog?q=' OR 1=1 --<script>alert(1)</script>")
    html = response.get_data(as_text=True)
    assert response.status_code == 200
    assert "Se encontraron 0 productos." in html
    assert "<script>alert(1)</script>" not in html          # Jinja2 lo escapa


def test_detalle_muestra_dato_particular(client):
    html = client.get("/product/5").get_data(as_text=True)
    assert "Anker" in html and "Compatibilidad" in html
    assert "₡14 900" in html


def test_producto_inexistente_da_404(client):
    response = client.get("/product/999")
    assert response.status_code == 404
    assert "No encontramos lo que buscás" in response.get_data(as_text=True)


def test_producto_inactivo_no_se_muestra(app, client):
    with app.app_context():
        db = get_db()
        db.execute("UPDATE products SET active = 0 WHERE id = 1")
        db.commit()
    assert client.get("/product/1").status_code == 404
    assert "Se encontraron 11 productos." in client.get("/catalog").get_data(as_text=True)
