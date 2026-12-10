"""
Pruebas del historial de pedidos en Mi cuenta (GET /account y GET /account/orders/<id>).
Cubren: historial vacío, solo pedidos propios, orden, detalle con precio de la compra,
404 para pedidos ajenos o inexistentes, acceso por rol y texto malicioso.
Datos ficticios: clientes ana@ejemplo.com y beto@ejemplo.com.
Responsable: Bianka Martínez Gamboa
"""
import pytest

from app.db import get_db
from app.models import order as order_model
from tests.conftest import login_as, make_user
from tests.test_cart_orders import VALID_FORM, add, checkout


# ---------- Ayudas ----------
def colones(amount):
    """25800 -> "₡25 800" con el espacio que no se corta que usa el filtro colones."""
    return "₡" + f"{amount:,}".replace(",", "\u00a0")


def create_order(app, user_id, lines, name="Cliente de prueba", address="Heredia, San Pablo, 200 m norte del parque"):
    """Crea un pedido de prueba con order_model. lines = [(product_id, cantidad), ...].
    Devuelve el id del pedido. Usa el nombre y precio actuales del producto, como la compra real."""
    with app.app_context():
        db = get_db()
        rows = [(db.execute("SELECT id, name, price FROM products WHERE id = ?", (pid,)).fetchone(), qty)
                for pid, qty in lines]
        total = sum(row["price"] * qty for row, qty in rows)
        data = {"name": name, "email": "cliente@ejemplo.com", "phone": "8888-8888", "address": address}
        order_id = order_model.insert_order(db, user_id, data, total, f"token-{user_id}-{total}-{len(lines)}-{id(rows)}")
        for row, qty in rows:
            order_model.insert_item(db, order_id, row["id"], row["name"], row["price"], qty)
        db.commit()
        return order_id


@pytest.fixture
def ana(app, client):
    user_id = make_user(app, "ana@ejemplo.com", name="Ana Pérez")
    login_as(client, user_id)
    return user_id


@pytest.fixture
def beto(app):
    return make_user(app, "beto@ejemplo.com", name="Beto Mora")


# ---------- Historial ----------
def test_mi_cuenta_muestra_nombre_y_correo(client, ana):
    html = client.get("/account").get_data(as_text=True)
    assert "Ana Pérez" in html and "ana@ejemplo.com" in html


def test_historial_vacio_muestra_aviso(client, ana):
    html = client.get("/account").get_data(as_text=True)
    assert "Todavía no tenés pedidos" in html
    assert "Ir al catálogo" in html


def test_historial_lista_los_pedidos_con_total_y_estado(app, client, ana):
    first = create_order(app, ana, [(9, 2)])             # 2 × ₡12 900 = ₡25 800
    second = create_order(app, ana, [(5, 1), (7, 3)])    # ₡14 900 + 3 × ₡8 500 = ₡40 400
    html = client.get("/account").get_data(as_text=True)
    assert "TA-%06d" % first in html and "TA-%06d" % second in html
    assert colones(25800) in html and colones(40400) in html
    assert "4 artículo(s)" in html                       # 1 + 3 unidades del segundo pedido
    assert "Confirmado" in html
    assert f"/account/orders/{first}" in html


def test_historial_muestra_primero_el_pedido_mas_reciente(app, client, ana):
    old = create_order(app, ana, [(9, 1)])
    new = create_order(app, ana, [(5, 1)])
    html = client.get("/account").get_data(as_text=True)
    assert html.index("TA-%06d" % new) < html.index("TA-%06d" % old)


def test_historial_no_muestra_pedidos_de_otro_cliente(app, client, ana, beto):
    mine = create_order(app, ana, [(9, 1)])
    theirs = create_order(app, beto, [(3, 2)], name="Beto Mora")
    html = client.get("/account").get_data(as_text=True)
    assert "TA-%06d" % mine in html
    assert "TA-%06d" % theirs not in html
    assert colones(109800) not in html                        # total del pedido de Beto


def test_compra_real_aparece_en_el_historial(app, client, ana):
    add(client, 9, 2)
    response, _ = checkout(client)
    assert "/confirmation" in response.headers["Location"]
    html = client.get("/account").get_data(as_text=True)
    assert "TA-000001" in html and colones(25800) in html


# ---------- Detalle ----------
def test_detalle_de_pedido_propio(app, client, ana):
    order_id = create_order(app, ana, [(9, 2), (5, 1)], name="Ana Pérez")
    response = client.get(f"/account/orders/{order_id}")
    html = response.get_data(as_text=True)
    assert response.status_code == 200
    assert "Mouse inalámbrico M240 Silent" in html and "Cargador de pared 67 W USB-C" in html
    assert colones(40700) in html                             # 2 × ₡12 900 + ₡14 900
    assert "Ana Pérez" in html and "8888-8888" in html and "Heredia, San Pablo" in html


def test_detalle_conserva_nombre_y_precio_de_la_compra(app, client, ana):
    order_id = create_order(app, ana, [(9, 1)])
    with app.app_context():                              # el catálogo cambia después de comprar
        db = get_db()
        db.execute("UPDATE products SET name = 'Mouse renombrado', price = 99999 WHERE id = 9")
        db.commit()
    html = client.get(f"/account/orders/{order_id}").get_data(as_text=True)
    assert "Mouse inalámbrico M240 Silent" in html and colones(12900) in html
    assert "Mouse renombrado" not in html and colones(99999) not in html


def test_pedido_de_otro_cliente_da_404(app, client, ana, beto):
    theirs = create_order(app, beto, [(3, 2)], name="Beto Mora")
    response = client.get(f"/account/orders/{theirs}")
    html = response.get_data(as_text=True)
    assert response.status_code == 404
    assert "Parlante portátil Flip Essential" not in html and "Beto Mora" not in html


def test_pedido_ajeno_e_inexistente_responden_igual(app, client, ana, beto):
    theirs = create_order(app, beto, [(3, 2)])
    foreign = client.get(f"/account/orders/{theirs}")
    missing = client.get("/account/orders/9999")
    assert foreign.status_code == missing.status_code == 404
    assert foreign.get_data() == missing.get_data()      # no se revela si el pedido existe


def test_id_de_pedido_no_numerico_da_404(client, ana):
    assert client.get("/account/orders/abc").status_code == 404
    assert client.get("/account/orders/-1").status_code == 404


# ---------- Acceso por rol ----------
def test_visitante_debe_ingresar(app, beto):
    order_id = create_order(app, beto, [(9, 1)])
    visitor = app.test_client()
    for url in ("/account", f"/account/orders/{order_id}"):
        response = visitor.get(url)
        assert response.status_code == 302 and "/login" in response.headers["Location"]


def test_administrador_no_entra_a_mi_cuenta(app, beto):
    order_id = create_order(app, beto, [(9, 1)])
    admin = app.test_client()
    login_as(admin, make_user(app, "admin@ejemplo.com", role="admin", name="Admin de prueba"))
    assert admin.get("/account").status_code == 403
    assert admin.get(f"/account/orders/{order_id}").status_code == 403


def test_cliente_desactivado_con_sesion_abierta_deja_de_ver_pedidos(app, client, ana):
    create_order(app, ana, [(9, 1)])
    with app.app_context():
        db = get_db()
        db.execute("UPDATE users SET active = 0 WHERE id = ?", (ana,))
        db.commit()
    response = client.get("/account")
    assert response.status_code == 302 and "/login" in response.headers["Location"]


# ---------- Texto malicioso ----------
def test_texto_malicioso_en_el_pedido_se_muestra_sin_ejecutarse(app, client, ana):
    payload = "<script>alert(1)</script>"
    order_id = create_order(app, ana, [(9, 1)], name=payload, address="<img src=x onerror=alert(1)> calle 1")
    with app.app_context():
        db = get_db()
        db.execute("UPDATE order_items SET product_name = ? WHERE order_id = ?", (payload, order_id))
        db.commit()
    for url in ("/account", f"/account/orders/{order_id}"):
        html = client.get(url).get_data(as_text=True)
        assert payload not in html                       # Jinja2 lo escapa
        assert "<img src=x" not in html
    assert "&lt;script&gt;alert(1)&lt;/script&gt;" in client.get(f"/account/orders/{order_id}").get_data(as_text=True)
