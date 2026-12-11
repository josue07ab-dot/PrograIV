"""
Pruebas de seguridad de acceso: registro, ingreso, bloqueo, sesión y
cambio de contraseña. Los usuarios se crean con las rutas reales.
Responsable: Andrea Córdoba Sevilla
"""
import time

from app.db import get_db

PASSWORD = "ClaveSegura-12345"          # 17 caracteres
EMAIL = "ana@ejemplo.com"


def register(client, email=EMAIL, password=PASSWORD, confirm=None, **extra):
    data = {
        "name": "Ana Prueba",
        "email": email,
        "password": password,
        "password_confirm": password if confirm is None else confirm,
    }
    data.update(extra)
    return client.post("/register", data=data)


def login(client, email=EMAIL, password=PASSWORD, **extra):
    data = {"email": email, "password": password}
    data.update(extra)
    return client.post("/login", data=data)


def user_row(app, email=EMAIL):
    with app.app_context():
        row = get_db().execute("SELECT * FROM users WHERE email = ?", (email,)).fetchone()
        return dict(row) if row else None


# ---------------------------- Registro ----------------------------

def test_registro_valido_crea_cliente(app, client):
    response = register(client)
    assert response.status_code == 302 and "/login" in response.headers["Location"]
    user = user_row(app)
    assert user is not None and user["role"] == "customer" and user["active"] == 1


def test_registro_correo_duplicado(app, client):
    register(client)
    response = register(client, email="  ANA@Ejemplo.com ")   # mismo correo normalizado
    assert response.status_code == 200
    assert "ya está registrado" in response.get_data(as_text=True)


def test_registro_clave_corta(app, client):
    response = register(client, password="corta123")
    assert response.status_code == 200
    assert "entre 15 y 128" in response.get_data(as_text=True)
    assert user_row(app) is None


def test_registro_confirmacion_distinta(app, client):
    response = register(client, confirm="OtraClaveDistinta-999")
    assert response.status_code == 200
    assert "no coinciden" in response.get_data(as_text=True)
    assert user_row(app) is None


def test_registro_no_permite_ser_administrador(app, client):
    register(client, role="admin")
    assert user_row(app)["role"] == "customer"


def test_sqlite_guarda_hash_scrypt_y_no_la_clave(app, client):
    register(client)
    password_hash = user_row(app)["password_hash"]
    assert password_hash.startswith("scrypt:")
    assert PASSWORD not in password_hash


# ------------------------------ Acceso ------------------------------

def test_acceso_valido_abre_la_sesion(app, client):
    register(client)
    response = login(client)
    assert response.status_code == 302
    assert client.get("/account").status_code == 200
    with client.session_transaction() as sess:
        assert sess.get("user_id") == user_row(app)["id"]
        assert sess.permanent is True
        assert set(sess.keys()) <= {"user_id", "_permanent", "csrf_token"}


def test_acceso_invalido_usa_mensaje_generico(app, client):
    register(client)
    wrong_pass = login(client, password="ClaveIncorrecta-0000").get_data(as_text=True)
    no_user = login(client, email="nadie@ejemplo.com").get_data(as_text=True)
    assert "Correo o contraseña incorrectos" in wrong_pass
    assert "Correo o contraseña incorrectos" in no_user
    with client.session_transaction() as sess:
        assert "user_id" not in sess


def test_cuenta_inactiva_recibe_el_mismo_mensaje(app, client):
    register(client)
    with app.app_context():
        db = get_db()
        db.execute("UPDATE users SET active = 0 WHERE email = ?", (EMAIL,))
        db.commit()
    html = login(client).get_data(as_text=True)
    assert "Correo o contraseña incorrectos" in html


def test_bloqueo_tras_cinco_intentos_fallidos(app, client):
    register(client)
    for _ in range(5):
        login(client, password="ClaveIncorrecta-0000")
    response = login(client)                       # incluso con la clave correcta
    assert response.status_code == 429
    assert "Demasiados intentos" in response.get_data(as_text=True)
    with client.session_transaction() as sess:
        assert "user_id" not in sess


def test_next_externo_se_ignora(app, client):
    register(client)
    response = login(client, next="//sitio-malicioso.com")
    assert response.status_code == 302
    assert "sitio-malicioso" not in response.headers["Location"]


def test_cierre_de_sesion(app, client):
    register(client)
    login(client)
    assert client.post("/logout").status_code == 302
    response = client.get("/account")
    assert response.status_code == 302 and "/login" in response.headers["Location"]


def test_sesion_caduca_tras_30_minutos_de_inactividad(app, client, monkeypatch):
    """La cookie firmada vence en el SERVIDOR: aunque el navegador la reenvíe, ya no sirve."""
    register(client)
    login(client)
    start = time.time()

    # 29 minutos después: la sesión sigue activa y se renueva con esta solicitud
    monkeypatch.setattr(time, "time", lambda: start + 29 * 60)
    assert client.get("/account").status_code == 200

    # 31 minutos sin actividad desde la última solicitud: hay que ingresar de nuevo
    monkeypatch.setattr(time, "time", lambda: start + 29 * 60 + 31 * 60)
    response = client.get("/account")
    assert response.status_code == 302 and "/login" in response.headers["Location"]


# --------------------- Cambio de nombre y contraseña ---------------------

def test_cambiar_nombre(app, client):
    register(client)
    login(client)
    client.post("/account/name", data={"name": "Ana Nueva"})
    assert user_row(app)["name"] == "Ana Nueva"


def test_cambiar_clave_con_actual_incorrecta(app, client):
    register(client)
    login(client)
    before = user_row(app)["password_hash"]
    response = client.post("/account/password", follow_redirects=True, data={
        "current_password": "ClaveIncorrecta-0000",
        "new_password": "NuevaClaveSegura-67890",
        "new_password_confirm": "NuevaClaveSegura-67890",
    })
    assert "contraseña actual es incorrecta" in response.get_data(as_text=True)
    assert user_row(app)["password_hash"] == before


def test_cambiar_clave_valido(app, client):
    register(client)
    login(client)
    client.post("/account/password", data={
        "current_password": PASSWORD,
        "new_password": "NuevaClaveSegura-67890",
        "new_password_confirm": "NuevaClaveSegura-67890",
    })
    client.post("/logout")
    assert login(client, password=PASSWORD).status_code == 200            # la vieja ya no sirve
    assert login(client, password="NuevaClaveSegura-67890").status_code == 302