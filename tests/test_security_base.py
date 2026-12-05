"""
Pruebas de la base de seguridad: permisos por rol y usuarios desactivados.
Cada integrante agrega aquí las pruebas de sus rutas protegidas.
Responsable: Limberth Arce Orúe
"""
from app.db import get_db
from tests.conftest import login_as, make_user


def test_visitante_es_enviado_a_ingresar(client):
    for path in ("/cart", "/checkout", "/account", "/admin"):
        response = client.get(path)
        assert response.status_code == 302
        assert "/login" in response.headers["Location"]


def test_cliente_no_entra_al_panel_admin(app, client):
    login_as(client, make_user(app, "cliente@ejemplo.com"))
    assert client.get("/admin").status_code == 403


def test_admin_no_usa_el_carrito(app, client):
    login_as(client, make_user(app, "admin@ejemplo.com", role="admin"))
    assert client.get("/cart").status_code == 403
    assert client.get("/admin").status_code == 200


def test_usuario_desactivado_pierde_la_sesion(app, client):
    user_id = make_user(app, "cliente2@ejemplo.com")
    login_as(client, user_id)
    assert client.get("/account").status_code == 200
    with app.app_context():
        db = get_db()
        db.execute("UPDATE users SET active = 0 WHERE id = ?", (user_id,))
        db.commit()
    response = client.get("/account")
    assert response.status_code == 302 and "/login" in response.headers["Location"]


def test_cookie_de_sesion_es_segura(app):
    assert app.config["SESSION_COOKIE_HTTPONLY"] is True
    assert app.config["SESSION_COOKIE_SAMESITE"] == "Lax"
    assert app.config["PERMANENT_SESSION_LIFETIME"].total_seconds() == 30 * 60


def test_el_menu_cambia_segun_el_rol(app, client):
    assert "Ingresar" in client.get("/").get_data(as_text=True)
    login_as(client, make_user(app, "cliente3@ejemplo.com"))
    html = client.get("/").get_data(as_text=True)
    assert "Mi cuenta" in html and "Cerrar sesión" in html and "Ingresar" not in html
