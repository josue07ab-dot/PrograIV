"""
Pruebas del carrito persistente y de la compra transaccional.
Cubren las pruebas de aceptación del enunciado del Avance 2:
persistencia, separación de clientes, manipulación de datos, compra válida,
compra rechazada, reenvío y acceso, y la última unidad con dos carritos.
Datos ficticios: clientes ana@ejemplo.com y beto@ejemplo.com.
Responsable: Limberth Arce Orúe
"""
import threading

import pytest

from app.db import get_db
from app.models import order as order_model
from tests.conftest import login_as, make_user

VALID_FORM = {
    "name": "Ana Pérez", "email": "ana@ejemplo.com", "phone": "8888-8888",
    "address": "Heredia, San Pablo, 200 m norte del parque", "accept": "on",
}


# ---------- Ayudas ----------
def query(app, sql, params=()):
    with app.app_context():
        return get_db().execute(sql, params).fetchall()


def scalar(app, sql, params=()):
    return query(app, sql, params)[0][0]


def cart_lines(app, user_id):
    return {r["product_id"]: r["quantity"] for r in query(
        app, "SELECT ci.product_id, ci.quantity FROM carts c JOIN cart_items ci ON ci.cart_id = c.id "
             "WHERE c.user_id = ?", (user_id,))}


def add(client, product_id, quantity, **extra):
    return client.post("/cart/add", data={"product_id": product_id, "quantity": quantity, **extra})


def checkout(client, form=None):
    """Abre el formulario (genera el token) y lo envía. Devuelve (respuesta, token)."""
    client.get("/checkout")
    with client.session_transaction() as sess:
        token = sess.get("checkout_token")
    data = dict(form or VALID_FORM, checkout_token=token)
    return client.post("/checkout", data=data), token


@pytest.fixture
def ana(app, client):
    user_id = make_user(app, "ana@ejemplo.com", name="Ana Pérez")
    login_as(client, user_id)
    return user_id


# ---------- Carrito ----------
def test_agregar_repetido_acumula(app, client, ana):
    add(client, 9, 1)
    add(client, 9, 2)
    assert cart_lines(app, ana) == {9: 3}


@pytest.mark.parametrize("bad", ["0", "-1", "1.5", "abc", "", "1000"])
def test_rechaza_cantidades_invalidas(app, client, ana, bad):
    response = add(client, 9, bad)
    assert response.status_code == 302
    assert cart_lines(app, ana) == {}


def test_rechaza_mas_que_las_existencias(app, client, ana):
    add(client, 8, 3)                     # la base de carga tiene 3 unidades
    add(client, 8, 1)                     # una más ya no alcanza
    assert cart_lines(app, ana) == {8: 3}


def test_rechaza_producto_agotado_o_inactivo(app, client, ana):
    add(client, 4, 1)                     # id 4 está agotado
    with app.app_context():
        db = get_db()
        db.execute("UPDATE products SET active = 0 WHERE id = 1")
        db.commit()
    add(client, 1, 1)
    assert cart_lines(app, ana) == {}


def test_actualizar_eliminar_y_vaciar(app, client, ana):
    add(client, 9, 2)
    add(client, 5, 1)
    client.post("/cart/update", data={"product_id": 9, "action": "increase"})
    assert cart_lines(app, ana)[9] == 3
    client.post("/cart/update", data={"product_id": 9, "action": "decrease"})
    client.post("/cart/update", data={"product_id": 9, "action": "set", "quantity": "5"})
    assert cart_lines(app, ana)[9] == 5
    client.post("/cart/update", data={"product_id": 9, "action": "set", "quantity": "0"})
    assert cart_lines(app, ana)[9] == 5   # 0 se rechaza
    client.post("/cart/remove", data={"product_id": 5})
    assert cart_lines(app, ana) == {9: 5}
    client.post("/cart/clear")
    assert cart_lines(app, ana) == {}


def test_persistencia_en_otro_navegador(app, client, ana):
    add(client, 3, 2)
    client.post("/logout")
    other_browser = app.test_client()     # otra cookie, otra sesión
    login_as(other_browser, ana)
    html = other_browser.get("/cart").get_data(as_text=True)
    assert "Parlante portátil Flip Essential" in html
    assert "₡109 800" in html        # 2 × ₡54 900


def test_dos_clientes_tienen_carritos_independientes(app, client, ana):
    beto = make_user(app, "beto@ejemplo.com", name="Beto Mora")
    other = app.test_client()
    login_as(other, beto)
    add(client, 1, 1)
    add(other, 6, 2)
    assert cart_lines(app, ana) == {1: 1}
    assert cart_lines(app, beto) == {6: 2}


def test_dos_sesiones_del_mismo_cliente_ven_el_mismo_carrito(app, client, ana):
    second = app.test_client()
    login_as(second, ana)
    add(client, 1, 1)
    add(second, 1, 1)
    assert cart_lines(app, ana) == {1: 2}


def test_precio_enviado_por_el_navegador_se_ignora(app, client, ana):
    add(client, 9, 2, price="1", subtotal="1", total="1")
    response, _ = checkout(client, dict(VALID_FORM, total="1", price="1"))
    assert response.status_code == 302
    assert scalar(app, "SELECT total FROM orders") == 2 * 12900


# ---------- Compra ----------
def test_compra_valida(app, client, ana):
    add(client, 9, 3)                     # mouse: 20 en stock, ₡12 900
    add(client, 5, 1)                     # cargador: 25 en stock, ₡14 900
    response, _ = checkout(client)
    assert response.status_code == 302 and "/confirmation" in response.headers["Location"]

    order = query(app, "SELECT * FROM orders")[0]
    assert order["total"] == 3 * 12900 + 14900 and order["user_id"] == ana
    items = query(app, "SELECT * FROM order_items ORDER BY product_id")
    assert [(i["product_id"], i["quantity"], i["subtotal"]) for i in items] == [(5, 1, 14900), (9, 3, 38700)]
    assert scalar(app, "SELECT stock FROM products WHERE id = 9") == 17
    assert scalar(app, "SELECT stock FROM products WHERE id = 5") == 24
    assert cart_lines(app, ana) == {}

    html = client.get(response.headers["Location"]).get_data(as_text=True)
    assert "TA-000001" in html and "₡53 600" in html


def test_detalle_conserva_nombre_y_precio_de_la_compra(app, client, ana):
    add(client, 9, 1)
    checkout(client)
    with app.app_context():
        db = get_db()
        db.execute("UPDATE products SET name = 'Mouse renombrado', price = 99999 WHERE id = 9")
        db.commit()
    item = query(app, "SELECT product_name, unit_price FROM order_items")[0]
    assert (item["product_name"], item["unit_price"]) == ("Mouse inalámbrico M240 Silent", 12900)


def test_compra_rechazada_por_stock_no_deja_nada_a_medias(app, client, ana):
    add(client, 9, 2)
    add(client, 3, 5)                     # parlante: 5 en stock
    with app.app_context():               # otro cliente compró mientras tanto
        db = get_db()
        db.execute("UPDATE products SET stock = 4 WHERE id = 3")
        db.commit()
    checkout(client)
    assert scalar(app, "SELECT COUNT(*) FROM orders") == 0
    assert scalar(app, "SELECT COUNT(*) FROM order_items") == 0
    assert scalar(app, "SELECT stock FROM products WHERE id = 9") == 20   # no se descontó nada
    assert cart_lines(app, ana) == {9: 2, 3: 5}                           # carrito intacto


def test_error_de_escritura_revierte_todo(app, client, ana, monkeypatch):
    add(client, 9, 1)
    add(client, 5, 1)
    calls = {"n": 0}
    original = order_model.insert_item

    def failing_insert(*args, **kwargs):
        calls["n"] += 1
        if calls["n"] == 2:
            raise RuntimeError("falla simulada al guardar el detalle")
        return original(*args, **kwargs)

    monkeypatch.setattr(order_model, "insert_item", failing_insert)
    with pytest.raises(RuntimeError):
        checkout(client)
    assert scalar(app, "SELECT COUNT(*) FROM orders") == 0
    assert scalar(app, "SELECT stock FROM products WHERE id = 9") == 20
    assert cart_lines(app, ana) == {9: 1, 5: 1}


def test_formulario_invalido_no_crea_pedido(app, client, ana):
    add(client, 9, 1)
    response, _ = checkout(client, dict(VALID_FORM, email="ana@correo", phone="123", accept=""))
    html = response.get_data(as_text=True)
    assert "3 campo(s) por corregir" in html
    assert scalar(app, "SELECT COUNT(*) FROM orders") == 0
    assert cart_lines(app, ana) == {9: 1}


def test_no_se_compra_con_carrito_vacio(app, client, ana):
    response = client.get("/checkout")
    assert response.status_code == 302 and response.headers["Location"].endswith("/cart")
    client.post("/checkout", data=dict(VALID_FORM, checkout_token="inventado"))
    assert scalar(app, "SELECT COUNT(*) FROM orders") == 0


def test_reenvio_y_recarga_no_duplican_el_pedido(app, client, ana):
    add(client, 9, 1)
    first, token = checkout(client)
    again = client.post("/checkout", data=dict(VALID_FORM, checkout_token=token))  # mismo envío
    assert again.headers["Location"] == first.headers["Location"]
    for _ in range(3):
        client.get(first.headers["Location"])                                       # recargar
    assert scalar(app, "SELECT COUNT(*) FROM orders") == 1


def test_otro_cliente_no_ve_el_pedido_y_el_visitante_debe_ingresar(app, client, ana):
    add(client, 9, 1)
    response, _ = checkout(client)
    url = response.headers["Location"]

    beto = app.test_client()
    login_as(beto, make_user(app, "beto@ejemplo.com"))
    assert beto.get(url).status_code == 404

    visitor = app.test_client()
    response = visitor.get(url)
    assert response.status_code == 302 and "/login" in response.headers["Location"]
    response = visitor.post("/cart/add", data={"product_id": 9, "quantity": 1})
    assert "/login" in response.headers["Location"]


def test_dos_carritos_compiten_por_la_ultima_unidad(app):
    with app.app_context():
        db = get_db()
        db.execute("UPDATE products SET stock = 1 WHERE id = 7")
        db.commit()
    users = [make_user(app, f"cliente{i}@ejemplo.com") for i in (1, 2)]
    clients = []
    for user_id in users:
        c = app.test_client()
        login_as(c, user_id)
        add(c, 7, 1)
        c.get("/checkout")
        clients.append(c)

    barrier = threading.Barrier(2)
    results = {}

    def buy(index):
        c = clients[index]
        with c.session_transaction() as sess:
            token = sess["checkout_token"]
        barrier.wait()  # las dos compras salen al mismo tiempo
        results[index] = c.post("/checkout", data=dict(VALID_FORM, checkout_token=token))

    threads = [threading.Thread(target=buy, args=(i,)) for i in (0, 1)]
    for t in threads:
        t.start()
    for t in threads:
        t.join()

    locations = sorted(r.headers["Location"] for r in results.values())
    assert sum("/confirmation" in loc for loc in locations) == 1      # solo una compra
    assert sum(loc.endswith("/cart") for loc in locations) == 1       # la otra vuelve al carrito
    assert scalar(app, "SELECT COUNT(*) FROM orders") == 1
    assert scalar(app, "SELECT stock FROM products WHERE id = 7") == 0
    loser = users[0] if cart_lines(app, users[0]) else users[1]
    assert cart_lines(app, loser) == {7: 1}                            # su carrito se conserva


def test_formulario_sin_token_csrf_se_rechaza(app):
    app.config["WTF_CSRF_ENABLED"] = True
    c = app.test_client()
    login_as(c, make_user(app, "csrf@ejemplo.com"))
    response = c.post("/cart/add", data={"product_id": 9, "quantity": 1})
    assert response.status_code == 400
    assert "El formulario venció" in response.get_data(as_text=True)


def test_archivos_estaticos_no_reescriben_la_cookie_de_sesion(app, client):
    """Una imagen que termina de cargar tarde no debe borrar el checkout_token."""
    login_as(client, make_user(app, "ana@ejemplo.com"))
    resp = client.get("/static/css/styles.css")
    assert resp.status_code == 200
    assert "Set-Cookie" not in resp.headers
    # Una página normal sí renueva la sesión (30 minutos de inactividad)
    assert "Set-Cookie" in client.get("/").headers
