# TecnoAccesorios — Proyecto final Programación IV (Grupo 1)

Tienda en línea de accesorios tecnológicos. Dato particular: **marca y compatibilidad**.
Avance 2: aplicación web con **Flask**, plantillas **Jinja2** y base de datos **SQLite**, organizada con el patrón **Modelo-Vista-Controlador**.

Integrantes: Limberth Arce Orúe · Josué Abarca Barahona · Bianka Martínez Gamboa · Andrea Córdoba Sevilla

> La versión del Avance 1 (HTML, CSS y JavaScript sin servidor) quedó guardada en la etiqueta de Git `avance1`.

---

## 1. Requisitos

- Python 3.11 o superior (`python --version`)
- Git
- Navegador Chrome o Edge

## 2. Instalación desde cero

Los comandos se ejecutan en la terminal, dentro de la carpeta del proyecto.

### Windows (PowerShell, por ejemplo la terminal de VS Code)

```powershell
# 1. Descargar el proyecto
git clone https://github.com/josue07ab-dot/PrograIV.git
cd PrograIV

# 2. Crear y activar el entorno virtual
python -m venv .venv
.venv\Scripts\Activate.ps1
#    Si PowerShell no deja activarlo, ejecutar una sola vez:
#    Set-ExecutionPolicy -Scope CurrentUser RemoteSigned

# 3. Instalar las dependencias
pip install -r requirements.txt

# 4. Configurar la clave de sesión
copy .env.example .env
python -c "import secrets; print(secrets.token_hex(32))"
#    Copiar el texto que aparece y pegarlo en .env después de SECRET_KEY=

# 5. Crear la base de datos con los 12 productos
python -m scripts.init_db

# 6. Crear el administrador (pide la contraseña sin mostrarla, 15 a 128 caracteres)
python -m scripts.create_admin --name "Administrador" --email admin@tecnoaccesorios.cr

# 7. Iniciar la tienda
python run.py
```

Abrir **http://127.0.0.1:5000** en el navegador. Para detener el servidor: `Ctrl + C`.

### Linux, macOS o WSL (Bash)

```bash
git clone https://github.com/josue07ab-dot/PrograIV.git && cd PrograIV
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env      # y pegar la clave generada en SECRET_KEY=
python -c "import secrets; print(secrets.token_hex(32))"
python -m scripts.init_db
python -m scripts.create_admin --name "Administrador" --email admin@tecnoaccesorios.cr
python run.py
```

### Cada vez que se vuelve a trabajar

```powershell
.venv\Scripts\Activate.ps1     # (Linux: source .venv/bin/activate)
python run.py
```

Para **reiniciar la base** a su estado inicial: `python -m scripts.init_db` (borra todo, incluidos usuarios y pedidos) y volver a crear el administrador.

## 3. Pruebas automáticas

```powershell
python -m pytest
```

Resultado esperado: **149 passed**. Cada prueba usa una base temporal: nunca modifica `instance/tienda.sqlite3`.

## 4. Estructura (MVC)

```
PrograIV/
├── app/
│   ├── __init__.py          creación de la aplicación, CSRF, Blueprints y páginas de error
│   ├── db.py                conexión SQLite (claves foráneas activas) y transacciones
│   ├── schema.sql           tablas, claves y restricciones
│   ├── security.py          usuario en sesión, login_required y role_required
│   ├── utils.py             filtros de Jinja2: colones y disponibilidad
│   ├── models/              MODELO: consultas parametrizadas
│   │   category.py  product.py  user.py  cart.py  order.py  contact.py
│   ├── controllers/         CONTROLADOR: rutas (Blueprints)
│   │   catalog_controller.py  auth_controller.py  account_controller.py
│   │   cart_controller.py  order_controller.py  contact_controller.py  admin_controller.py
│   ├── services/
│   │   purchase_service.py  transacción de compra
│   ├── templates/           VISTA: base.html, _messages.html y una carpeta por módulo
│   └── static/              css/  js/  img/
├── scripts/
│   ├── init_db.py           crea la base y carga los datos
│   ├── seed_data.py         12 productos y 3 categorías
│   └── create_admin.py      crea el primer administrador
├── tests/                   pruebas con pytest
├── instance/                base de datos (NO se publica)
├── config.py   run.py   requirements.txt   .env.example   .gitignore
└── README.md
```

## 5. Rutas

Las rutas que solo consultan usan GET; las que cambian datos usan POST con token CSRF.

| Ruta | Método | Acceso | Finalidad |
| --- | --- | --- | --- |
| `/` | GET | Público | Inicio con categorías y destacados |
| `/catalog?q=&category=` | GET | Público | Catálogo, búsqueda sin tildes y filtro por categoría |
| `/product/<id>` | GET | Público | Detalle (404 si no existe o está inactivo) |
| `/contact` | GET, POST | Público | Formulario de contacto; confirma solo si se guardó |
| `/register` | GET, POST | Visitante | Registro de clientes (rol siempre cliente) |
| `/login` | GET, POST | Visitante | Acceso con bloqueo temporal (5 intentos, 15 minutos) |
| `/logout` | POST | Con sesión | Cerrar sesión |
| `/account` | GET | Cliente | Datos e historial de pedidos propios |
| `/account/name` | POST | Cliente | Cambiar nombre |
| `/account/password` | POST | Cliente | Cambiar contraseña (actual, nueva y confirmación) |
| `/account/orders/<id>` | GET | Cliente dueño | Detalle de un pedido propio (404 si es de otro) |
| `/cart` | GET | Cliente | Ver carrito |
| `/cart/add` | POST | Cliente | Agregar (acumula la cantidad) |
| `/cart/update` | POST | Cliente | Sumar, restar o fijar la cantidad |
| `/cart/remove` | POST | Cliente | Eliminar un producto |
| `/cart/clear` | POST | Cliente | Vaciar el carrito |
| `/checkout` | GET, POST | Cliente | Finalizar compra (transacción única) |
| `/order/<id>/confirmation` | GET | Cliente dueño | Confirmación del pedido (404 si es de otro) |
| `/admin` | GET | Administrador | Resumen del panel |
| `/admin/products` | GET | Administrador | Inventario, activos e inactivos |
| `/admin/products/new` | GET, POST | Administrador | Crear producto |
| `/admin/products/<id>/edit` | GET, POST | Administrador | Editar producto y existencias |
| `/admin/products/<id>/toggle` | POST | Administrador | Activar o desactivar (nunca borrar) |
| `/admin/orders` | GET | Administrador | Listado de pedidos |
| `/admin/orders/<id>` | GET | Administrador | Detalle de un pedido |
| `/admin/customers` | GET | Administrador | Clientes y su estado |
| `/admin/customers/<id>/toggle` | POST | Administrador | Activar o desactivar un cliente |
| `/admin/messages` | GET | Administrador | Mensajes de contacto recibidos |

Un visitante que entra a una ruta de cliente o de administrador es enviado a Ingresar.
Un usuario con sesión pero sin el rol correcto recibe 403 (acceso denegado).

## 6. Reglas para todos

1. **Código en inglés, comentarios en español**, textos de la tienda en español.
2. **Modelo** (`models/`): solo SQL con parámetros `?`. Nunca concatenar texto del usuario.
3. **Controlador** (`controllers/`): valida entradas, revisa permisos con `role_required` y llama al modelo. No escribe SQL.
4. **Vista** (`templates/`): extiende `base.html`. No ejecuta SQL ni decide permisos. No usar `|safe` con datos de usuarios.
5. Todo formulario POST lleva `<input type="hidden" name="csrf_token" value="{{ csrf_token() }}">`.
6. Después de un POST que guarda datos: `flash(...)` y `redirect(...)`.
7. Usar como ejemplo `catalog_controller.py`, `models/product.py` y `templates/catalog/`.
8. Nunca subir `.env`, `instance/` ni `tienda.sqlite3` (ya están en `.gitignore`).

## 7. Trabajo con Git (ramas)

```powershell
git checkout main
git pull origin main
git checkout -b andrea-auth          # una rama por integrante y tarea
# ... programar, probar con python -m pytest ...
git add .
git commit -m "Andrea: registro de clientes"
git push origin andrea-auth
```

Luego crear un **Pull Request** en GitHub hacia `main`. Nadie sube directo a `main` hasta la integración del jueves 10 de diciembre.

## 8. Configuración de sesión y seguridad

| Configuración | Local (HTTP) | Publicado (HTTPS) |
| --- | --- | --- |
| `SECRET_KEY` | En `.env`, nunca en el código | Igual |
| Caducidad por inactividad | 30 minutos | 30 minutos |
| Cookie `HttpOnly` / `SameSite` | Sí / `Lax` | Sí / `Lax` |
| Cookie `Secure` | `SESSION_COOKIE_SECURE=0` | `SESSION_COOKIE_SECURE=1` |
| Depuración | `FLASK_DEBUG=1` solo en desarrollo | `FLASK_DEBUG=0` |
| Bloqueo de acceso | 5 intentos fallidos, 15 minutos (`.env`) | Igual |

Las contraseñas se guardan solo como hash **scrypt** (Werkzeug). No hay credenciales predeterminadas: el administrador se crea con `scripts/create_admin.py`.
