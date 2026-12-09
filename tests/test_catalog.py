"""
Pruebas del catálogo dinámico (SQLite + Jinja2).
Responsable: Bianka Martínez Gamboa
"""
from app.db import get_db
from tests.conftest import login_as, make_user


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


# ---------- Avance 2: ampliación de las pruebas del catálogo (Bianka) ----------
def test_categoria_inexistente_se_ignora_y_muestra_todo(client):
    html = client.get("/catalog?category=no-existe").get_data(as_text=True)
    assert "Se encontraron 12 productos." in html


def test_producto_inactivo_no_aparece_en_busqueda_ni_en_inicio(app, client):
    with app.app_context():
        db = get_db()
        db.execute("UPDATE products SET active = 0 WHERE id = 1")      # destacado de audio
        db.commit()
    assert "Audífonos inalámbricos Tune 520BT" not in client.get("/catalog?q=tune").get_data(as_text=True)
    assert "Audífonos inalámbricos Tune 520BT" not in client.get("/").get_data(as_text=True)
    assert "Se encontraron 11 productos." in client.get("/catalog").get_data(as_text=True)


def test_url_de_producto_no_numerica_da_404(client):
    assert client.get("/product/abc").status_code == 404
    assert client.get("/product/-1").status_code == 404


def test_detalle_agotado_no_permite_agregar(app, client):
    login_as(client, make_user(app, "ana@ejemplo.com"))
    html = client.get("/product/4").get_data(as_text=True)               # id 4: 0 existencias
    assert "Agotado" in html and "Sin existencias" in html
    assert 'action="/cart/add"' not in html


def test_detalle_con_existencias_ofrece_agregar_solo_al_cliente(app, client):
    assert "iniciá sesión" in client.get("/product/5").get_data(as_text=True)       # visitante
    assert 'action="/cart/add"' not in client.get("/product/5").get_data(as_text=True)
    login_as(client, make_user(app, "ana@ejemplo.com"))
    assert 'action="/cart/add"' in client.get("/product/5").get_data(as_text=True)  # cliente


def test_detalle_muestra_galeria_y_credito_de_la_foto(client):
    html = client.get("/product/1").get_data(as_text=True)               # 2 fotos
    assert "foto 1 de 2" in html and "Valentina Tamayo en Unsplash" in html
    html = client.get("/product/11").get_data(as_text=True)              # 1 sola foto: sin miniaturas
    assert "Ver foto 1 de" not in html


def test_semilla_tiene_datos_coherentes(app):
    with app.app_context():
        db = get_db()
        products = db.execute("SELECT * FROM products ORDER BY id").fetchall()
        assert [p["id"] for p in products] == list(range(1, 13))
        for p in products:
            assert p["price"] > 0 and p["stock"] >= 0                    # enteros, en colones
            assert p["brand"].strip() and p["compatibility"].strip()     # dato particular completo
            assert db.execute("SELECT COUNT(*) FROM product_images WHERE product_id = ?",
                              (p["id"],)).fetchone()[0] >= 1
        assert sum(p["featured"] for p in products) == 4                 # los 4 del inicio
        assert [p["id"] for p in products if p["stock"] == 0] == [4]     # único agotado, a propósito


def test_paginas_declaran_vista_adaptable_y_cuadricula_responsive(app, client):
    login_as(client, make_user(app, "ana@ejemplo.com"))
    for url in ("/", "/catalog", "/product/5", "/account"):
        html = client.get(url).get_data(as_text=True)
        assert 'name="viewport" content="width=device-width, initial-scale=1.0"' in html
        assert "navbar-expand-lg" in html                                # menú que se pliega en móvil
    html = client.get("/catalog").get_data(as_text=True)
    assert "row-cols-1 row-cols-sm-2 row-cols-lg-3 row-cols-xl-4" in html
