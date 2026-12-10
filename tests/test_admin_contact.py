"""
Pruebas del panel administrativo y del formulario de contacto.
Cubren: acceso por rol (GET y POST), validación de productos, activar/desactivar
sin borrar, cliente desactivado con sesión abierta, contacto válido e inválido y
texto malicioso que se muestra sin ejecutarse. Datos ficticios.
Responsable: Josué Abarca Barahona
"""
import sqlite3

import pytest

from app.db import get_db
from app.models import contact as contact_model
from tests.conftest import login_as, make_user

XSS = '<script>alert("xss")</script>'
XSS_ESCAPED = "&lt;script&gt;alert(&#34;xss&#34;)&lt;/script&gt;"

VALID_PRODUCT = {
    "name": "Cable USB-C trenzado", "description": "Cable de 1 m con carga rápida.",
    "category_id": "2", "price": "7900", "stock": "20",
    "brand": "Anker", "compatibility": "USB-C: Android, iPhone 15 y laptops",
}
VALID_CONTACT = {"name": "Ana Pérez", "email": "ana@ejemplo.com",
                 "subject": "Consulta de compatibilidad", "message": "¿Los audífonos sirven con iPhone?"}


# ---------- Ayudas ----------
def rows(app, sql, params=()):
    with app.app_context():
        return [tuple(r) for r in get_db().execute(sql, params).fetchall()]


def scalar(app, sql, params=()):
    return rows(app, sql, params)[0][0]


def snapshot(app):
    """Foto de todo lo que el panel podría modificar."""
    return (rows(app, "SELECT * FROM products ORDER BY id"),
            rows(app, "SELECT id, name, email, role, active FROM users ORDER BY id"),
            rows(app, "SELECT * FROM orders ORDER BY id"),
            rows(app, "SELECT * FROM contact_messages ORDER BY id"))


@pytest.fixture
def admin(app, client):
    uid = make_user(app, "admin@ejemplo.com", role="admin", name="Admin Prueba")
    login_as(client, uid)
    return uid


@pytest.fixture
def customer_id(app):
    return make_user(app, "cliente@ejemplo.com", name="Cliente Uno")


ADMIN_GETS = ["/admin", "/admin/products", "/admin/products/new", "/admin/products/1/edit",
              "/admin/orders", "/admin/customers", "/admin/messages"]


def admin_posts(customer_id):
    return [("/admin/products/new", VALID_PRODUCT),
            ("/admin/products/1/edit", {**VALID_PRODUCT, "name": "Hackeado"}),
            ("/admin/products/1/toggle", {"active": "0"}),
            (f"/admin/customers/{customer_id}/toggle", {"active": "0"})]


# ---------- Acceso: visitante y cliente ----------
def test_visitante_no_entra_ni_cambia_nada(app, client, customer_id):
    before = snapshot(app)
    for path in ADMIN_GETS:
        response = client.get(path)
        assert response.status_code == 302 and "/login" in response.headers["Location"], path
    for path, data in admin_posts(customer_id):
        response = client.post(path, data=data)
        assert response.status_code == 302 and "/login" in response.headers["Location"], path
    assert snapshot(app) == before


def test_cliente_no_entra_ni_cambia_nada(app, client, customer_id):
    login_as(client, customer_id)
    before = snapshot(app)
    for path in ADMIN_GETS:
        assert client.get(path).status_code == 403, path
    for path, data in admin_posts(customer_id):
        assert client.post(path, data=data).status_code == 403, path
    assert snapshot(app) == before


def test_admin_entra_a_todas_las_paginas(app, client, admin):
    for path in ADMIN_GETS:
        assert client.get(path).status_code == 200, path


def test_post_admin_sin_token_csrf_se_rechaza(app, client, admin):
    app.config["WTF_CSRF_ENABLED"] = True      # las pruebas lo apagan; aquí se enciende
    before = snapshot(app)
    assert client.post("/admin/products/1/toggle", data={"active": "0"}).status_code == 400
    assert client.post("/admin/products/new", data=VALID_PRODUCT).status_code == 400
    assert snapshot(app) == before


# ---------- Cliente desactivado con sesión abierta ----------
def test_cliente_desactivado_por_el_admin_deja_de_operar(app, client, admin, customer_id):
    cliente = app.test_client()
    login_as(cliente, customer_id)
    assert cliente.get("/account").status_code == 200
    assert cliente.get("/cart").status_code == 200

    response = client.post(f"/admin/customers/{customer_id}/toggle", data={"active": "0"})
    assert response.status_code == 302
    assert scalar(app, "SELECT active FROM users WHERE id = ?", (customer_id,)) == 0

    for path in ("/account", "/cart", "/checkout"):
        response = cliente.get(path)
        assert response.status_code == 302 and "/login" in response.headers["Location"], path
    assert cliente.post("/cart/add", data={"product_id": 9, "quantity": 1}).status_code == 302
    assert rows(app, "SELECT * FROM cart_items") == []

    # Reactivar devuelve el acceso (la sesión se había cerrado: hay que ingresar de nuevo)
    client.post(f"/admin/customers/{customer_id}/toggle", data={"active": "1"})
    assert scalar(app, "SELECT active FROM users WHERE id = ?", (customer_id,)) == 1


def test_no_se_puede_desactivar_a_un_administrador(app, client, admin):
    response = client.post(f"/admin/customers/{admin}/toggle", data={"active": "0"})
    assert response.status_code == 404
    assert scalar(app, "SELECT active FROM users WHERE id = ?", (admin,)) == 1


def test_estado_invalido_es_400_y_no_cambia_nada(app, client, admin, customer_id):
    before = snapshot(app)
    for value in ("", "2", "true", "-1"):
        assert client.post("/admin/products/1/toggle", data={"active": value}).status_code == 400
        assert client.post(f"/admin/customers/{customer_id}/toggle", data={"active": value}).status_code == 400
    assert snapshot(app) == before


def test_listado_de_clientes_nunca_muestra_hashes(app, client, admin, customer_id):
    html = client.get("/admin/customers").get_data(as_text=True)
    assert "cliente@ejemplo.com" in html
    assert "scrypt" not in html and "password" not in html.lower().replace("csrf_token", "")


# ---------- Productos ----------
def test_lista_incluye_activos_e_inactivos(app, client, admin):
    client.post("/admin/products/1/toggle", data={"active": "0"})
    html = client.get("/admin/products").get_data(as_text=True)
    assert "Inactivo" in html and "Activo" in html
    assert scalar(app, "SELECT COUNT(*) FROM products") == 12   # nada se borró


def test_crear_producto_valido(app, client, admin):
    response = client.post("/admin/products/new", data=VALID_PRODUCT)
    assert response.status_code == 302
    row = rows(app, "SELECT name, price, stock, category_id, brand, active FROM products WHERE name = ?",
               (VALID_PRODUCT["name"],))
    assert row == [("Cable USB-C trenzado", 7900, 20, 2, "Anker", 1)]


def test_precio_y_existencias_cero_son_validos(app, client, admin):
    data = {**VALID_PRODUCT, "name": "Producto en cero", "price": "0", "stock": "0"}
    assert client.post("/admin/products/new", data=data).status_code == 302


@pytest.mark.parametrize("field,value", [
    ("price", "-1"), ("price", "1.5"), ("price", "abc"), ("price", ""), ("price", "1e3"),
    ("price", " -5 "), ("price", "１２３"), ("price", "²"), ("price", "999999999"),
    ("stock", "-3"), ("stock", "2.0"), ("stock", "x"), ("stock", ""), ("stock", "99999999"),
    ("category_id", "999"), ("category_id", "0"), ("category_id", "abc"), ("category_id", ""),
    ("category_id", "-1"), ("name", "A"), ("name", "x" * 121), ("description", ""),
    ("description", "x" * 1001), ("brand", ""), ("compatibility", "x" * 301),
])
def test_producto_invalido_no_se_guarda(app, client, admin, field, value):
    before = snapshot(app)
    response = client.post("/admin/products/new", data={**VALID_PRODUCT, field: value})
    assert response.status_code == 400
    assert snapshot(app) == before
    # lo mismo al editar
    response = client.post("/admin/products/1/edit", data={**VALID_PRODUCT, field: value})
    assert response.status_code == 400
    assert snapshot(app) == before


def test_campo_faltante_no_rompe_el_servidor(app, client, admin):
    before = snapshot(app)
    assert client.post("/admin/products/new", data={}).status_code == 400
    assert snapshot(app) == before


def test_editar_producto_cambia_precio_y_existencias(app, client, admin):
    data = {**VALID_PRODUCT, "name": "Audífonos editados", "category_id": "1", "price": "31000", "stock": "7"}
    assert client.post("/admin/products/1/edit", data=data).status_code == 302
    assert rows(app, "SELECT name, price, stock, category_id FROM products WHERE id = 1") == \
        [("Audífonos editados", 31000, 7, 1)]


def test_formulario_de_edicion_muestra_los_datos_actuales(client, admin):
    html = client.get("/admin/products/1/edit").get_data(as_text=True)
    assert "Audífonos inalámbricos Tune 520BT" in html and "29900" in html


def test_producto_inexistente_es_404(client, admin):
    assert client.get("/admin/products/9999/edit").status_code == 404
    assert client.post("/admin/products/9999/edit", data=VALID_PRODUCT).status_code == 404
    assert client.post("/admin/products/9999/toggle", data={"active": "0"}).status_code == 404


def test_desactivar_no_borra_y_sale_de_la_tienda(app, client, admin):
    assert client.get("/product/1").status_code == 200
    client.post("/admin/products/1/toggle", data={"active": "0"})
    assert scalar(app, "SELECT COUNT(*) FROM products WHERE id = 1") == 1
    assert scalar(app, "SELECT active FROM products WHERE id = 1") == 0
    assert client.get("/product/1").status_code == 404           # la tienda ya no lo muestra
    assert "Tune 520BT" in client.get("/admin/products").get_data(as_text=True)   # el panel sí
    client.post("/admin/products/1/toggle", data={"active": "1"})
    assert client.get("/product/1").status_code == 200


def test_no_existe_ruta_para_borrar_productos(client, admin):
    assert client.post("/admin/products/1/delete").status_code in (404, 405)
    assert client.delete("/admin/products/1").status_code in (404, 405)


# ---------- Pedidos ----------
def test_admin_ve_listado_y_detalle_de_pedidos(app, client, admin, customer_id):
    cliente = app.test_client()
    login_as(cliente, customer_id)
    cliente.post("/cart/add", data={"product_id": 9, "quantity": 2})
    cliente.get("/checkout")
    with cliente.session_transaction() as sess:
        token = sess["checkout_token"]
    cliente.post("/checkout", data={"name": "Cliente Uno", "email": "cliente@ejemplo.com", "phone": "8888-8888",
                                    "address": "Heredia, San Pablo, 200 m norte", "accept": "on",
                                    "checkout_token": token})
    order_id = scalar(app, "SELECT id FROM orders")

    assert "Cliente Uno" in client.get("/admin/orders").get_data(as_text=True)
    detail = client.get(f"/admin/orders/{order_id}")
    assert detail.status_code == 200
    assert "Heredia, San Pablo" in detail.get_data(as_text=True)
    assert client.get("/admin/orders/9999").status_code == 404


# ---------- Contacto ----------
@pytest.mark.parametrize("field,value", [
    ("name", ""), ("name", "A"), ("name", "x" * 81),
    ("email", ""), ("email", "no-es-correo"), ("email", "a@b"), ("email", "x" * 120 + "@a.com"),
    ("subject", ""), ("subject", "ab"), ("subject", "x" * 121),
    ("message", ""), ("message", "corto"), ("message", "x" * 2001), ("message", " " * 20),
])
def test_contacto_invalido_no_guarda_ni_confirma(app, client, field, value):
    response = client.post("/contact", data={**VALID_CONTACT, field: value})
    assert response.status_code == 400
    html = response.get_data(as_text=True)
    assert "Recibimos tu mensaje" not in html
    assert scalar(app, "SELECT COUNT(*) FROM contact_messages") == 0
    # el formulario conserva lo que sí estaba bien
    if field != "name":
        assert "Ana Pérez" in html


def test_contacto_sin_campos_no_rompe(app, client):
    assert client.post("/contact", data={}).status_code == 400
    assert scalar(app, "SELECT COUNT(*) FROM contact_messages") == 0


def test_contacto_valido_guarda_y_confirma_despues_de_redirigir(app, client):
    response = client.post("/contact", data=VALID_CONTACT)
    assert response.status_code == 302 and response.headers["Location"].endswith("/contact")
    assert scalar(app, "SELECT COUNT(*) FROM contact_messages") == 1
    assert rows(app, "SELECT name, email, subject FROM contact_messages") == \
        [("Ana Pérez", "ana@ejemplo.com", "Consulta de compatibilidad")]
    html = client.get("/contact").get_data(as_text=True)
    assert "Recibimos tu mensaje" in html
    assert "Recibimos tu mensaje" not in client.get("/contact").get_data(as_text=True)   # el flash no se repite


def test_contacto_no_confirma_si_falla_el_guardado(app, client, monkeypatch):
    def boom(*_args):
        raise sqlite3.OperationalError("disco lleno")
    monkeypatch.setattr(contact_model, "save", boom)
    response = client.post("/contact", data=VALID_CONTACT)
    html = response.get_data(as_text=True)
    assert response.status_code == 500
    assert "No pudimos guardar" in html and "Recibimos tu mensaje" not in html
    assert "Consulta de compatibilidad" in html           # conserva lo escrito
    assert scalar(app, "SELECT COUNT(*) FROM contact_messages") == 0


def test_contacto_usa_las_clases_de_la_tienda(client):
    html = client.get("/contact").get_data(as_text=True)
    assert "form-card" in html and "form-control" in html and "btn-main" in html
    assert 'style="' not in html.split("<main", 1)[1].split("</main>", 1)[0]


def test_admin_lee_los_mensajes_de_contacto(client, admin):
    client.post("/contact", data=VALID_CONTACT)
    html = client.get("/admin/messages").get_data(as_text=True)
    assert "Consulta de compatibilidad" in html and "ana@ejemplo.com" in html


# ---------- Texto malicioso: se muestra, no se ejecuta ----------
def test_contacto_malicioso_se_guarda_como_texto_y_se_escapa(app, client, admin):
    client.post("/contact", data={**VALID_CONTACT, "subject": XSS, "message": XSS + " mensaje largo"})
    html = client.get("/admin/messages").get_data(as_text=True)
    assert "<script>alert" not in html
    assert XSS_ESCAPED in html


def test_formulario_de_contacto_no_ejecuta_lo_que_se_reenvia(client):
    payload = '"><img src=x onerror=alert(1)>'
    html = client.post("/contact", data={**VALID_CONTACT, "name": payload, "email": "mal"}).get_data(as_text=True)
    assert "<img src=x" not in html
    assert "&#34;&gt;&lt;img src=x onerror=alert(1)&gt;" in html


def test_producto_malicioso_se_escapa_en_panel_y_tienda(client, admin):
    data = {**VALID_PRODUCT, "name": XSS, "description": XSS, "brand": XSS, "compatibility": XSS}
    assert client.post("/admin/products/new", data=data).status_code == 302
    panel = client.get("/admin/products").get_data(as_text=True)
    assert "<script>alert" not in panel and XSS_ESCAPED in panel
    store = client.get("/catalog").get_data(as_text=True)
    assert "<script>alert" not in store and XSS_ESCAPED in store


def test_producto_malicioso_no_se_ejecuta_en_el_formulario_de_edicion(app, client, admin):
    payload = '"><script>alert(1)</script>'
    client.post("/admin/products/new", data={**VALID_PRODUCT, "name": payload})
    product_id = scalar(app, "SELECT id FROM products WHERE name = ?", (payload,))
    html = client.get(f"/admin/products/{product_id}/edit").get_data(as_text=True)
    assert "<script>alert(1)" not in html
    assert "&#34;&gt;&lt;script&gt;alert(1)&lt;/script&gt;" in html


def test_nombre_de_cliente_malicioso_se_escapa_en_el_panel(app, client, admin):
    make_user(app, "mal@ejemplo.com", name="<b onmouseover=alert(1)>Mal</b>")
    html = client.get("/admin/customers").get_data(as_text=True)
    assert "<b onmouseover" not in html and "&lt;b onmouseover=alert(1)&gt;" in html
