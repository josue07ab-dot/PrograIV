-- =========================================================
-- TecnoAccesorios - Esquema de la base de datos (SQLite)
-- ---------------------------------------------------------
-- Se ejecuta con:  flask init-db   (o python scripts/init_db.py)
-- BORRA y vuelve a crear todas las tablas.
-- Nombres en inglés (convención del proyecto). Equivalencia con
-- el enunciado: categories = categorias, products = productos,
-- users = usuarios, carts = carritos, cart_items = carrito_items,
-- orders = pedidos, order_items = pedido_items,
-- contact_messages = mensajes_contacto.
-- Responsable: Limberth Arce Orúe
-- =========================================================

PRAGMA foreign_keys = OFF;

DROP TABLE IF EXISTS order_items;
DROP TABLE IF EXISTS orders;
DROP TABLE IF EXISTS cart_items;
DROP TABLE IF EXISTS carts;
DROP TABLE IF EXISTS login_attempts;
DROP TABLE IF EXISTS users;
DROP TABLE IF EXISTS product_images;
DROP TABLE IF EXISTS products;
DROP TABLE IF EXISTS categories;
DROP TABLE IF EXISTS contact_messages;

PRAGMA foreign_keys = ON;

-- ---------- Catálogo ----------
CREATE TABLE categories (
    id      INTEGER PRIMARY KEY AUTOINCREMENT,
    slug    TEXT    NOT NULL UNIQUE CHECK (length(slug) BETWEEN 1 AND 40),
    name    TEXT    NOT NULL UNIQUE CHECK (length(name) BETWEEN 1 AND 60),
    image   TEXT    NOT NULL DEFAULT 'img/placeholder.svg'
);

CREATE TABLE products (
    id            INTEGER PRIMARY KEY AUTOINCREMENT,
    category_id   INTEGER NOT NULL REFERENCES categories(id) ON DELETE RESTRICT,
    name          TEXT    NOT NULL CHECK (length(name) BETWEEN 2 AND 120),
    description   TEXT    NOT NULL CHECK (length(description) BETWEEN 1 AND 1000),
    price         INTEGER NOT NULL CHECK (price >= 0),            -- colones enteros
    image         TEXT    NOT NULL DEFAULT 'img/placeholder.svg',  -- foto principal
    stock         INTEGER NOT NULL DEFAULT 0 CHECK (stock >= 0),   -- existencias
    brand         TEXT    NOT NULL CHECK (length(brand) BETWEEN 1 AND 60),          -- dato particular
    compatibility TEXT    NOT NULL CHECK (length(compatibility) BETWEEN 1 AND 300), -- dato particular
    featured      INTEGER NOT NULL DEFAULT 0 CHECK (featured IN (0, 1)),
    illustrative  INTEGER NOT NULL DEFAULT 0 CHECK (illustrative IN (0, 1)),       -- foto de modelo similar
    active        INTEGER NOT NULL DEFAULT 1 CHECK (active IN (0, 1)),             -- se desactiva, no se borra
    created_at    TEXT    NOT NULL DEFAULT (datetime('now', 'localtime'))
);
CREATE INDEX idx_products_category ON products(category_id);

-- Galería de fotos con crédito del autor (1 a 3 por producto)
CREATE TABLE product_images (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    product_id  INTEGER NOT NULL REFERENCES products(id) ON DELETE CASCADE,
    path        TEXT    NOT NULL,
    author      TEXT    NOT NULL DEFAULT '',
    source_url  TEXT    NOT NULL DEFAULT '',
    position    INTEGER NOT NULL DEFAULT 1 CHECK (position >= 1),
    UNIQUE (product_id, position)
);

-- ---------- Usuarios ----------
CREATE TABLE users (
    id             INTEGER PRIMARY KEY AUTOINCREMENT,
    name           TEXT    NOT NULL CHECK (length(name) BETWEEN 2 AND 80),
    email          TEXT    NOT NULL UNIQUE CHECK (email = lower(trim(email)) AND length(email) BETWEEN 3 AND 120),
    password_hash  TEXT    NOT NULL,                                -- scrypt con sal (Werkzeug)
    role           TEXT    NOT NULL DEFAULT 'customer' CHECK (role IN ('customer', 'admin')),
    active         INTEGER NOT NULL DEFAULT 1 CHECK (active IN (0, 1)),
    created_at     TEXT    NOT NULL DEFAULT (datetime('now', 'localtime'))
);

-- Intentos fallidos de acceso, para el bloqueo temporal (por correo y por IP)
CREATE TABLE login_attempts (
    id            INTEGER PRIMARY KEY AUTOINCREMENT,
    email         TEXT    NOT NULL,
    ip_address    TEXT    NOT NULL,
    attempted_at  TEXT    NOT NULL DEFAULT (datetime('now', 'localtime'))
);
CREATE INDEX idx_login_attempts_email ON login_attempts(email, attempted_at);
CREATE INDEX idx_login_attempts_ip ON login_attempts(ip_address, attempted_at);

-- ---------- Carrito ----------
CREATE TABLE carts (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id     INTEGER NOT NULL UNIQUE REFERENCES users(id) ON DELETE CASCADE,  -- un carrito por cliente
    created_at  TEXT    NOT NULL DEFAULT (datetime('now', 'localtime'))
);

CREATE TABLE cart_items (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    cart_id     INTEGER NOT NULL REFERENCES carts(id) ON DELETE CASCADE,
    product_id  INTEGER NOT NULL REFERENCES products(id) ON DELETE RESTRICT,
    quantity    INTEGER NOT NULL CHECK (quantity > 0),
    UNIQUE (cart_id, product_id)                                    -- sin productos repetidos
);

-- ---------- Pedidos ----------
CREATE TABLE orders (
    id             INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id        INTEGER NOT NULL REFERENCES users(id) ON DELETE RESTRICT,
    customer_name  TEXT    NOT NULL CHECK (length(customer_name) BETWEEN 3 AND 80),
    email          TEXT    NOT NULL CHECK (length(email) BETWEEN 3 AND 120),
    phone          TEXT    NOT NULL CHECK (length(phone) BETWEEN 8 AND 12),
    address        TEXT    NOT NULL CHECK (length(address) BETWEEN 10 AND 200),
    status         TEXT    NOT NULL DEFAULT 'confirmed'
                           CHECK (status IN ('confirmed', 'shipped', 'delivered', 'cancelled')),
    total          INTEGER NOT NULL CHECK (total >= 0),             -- calculado en el servidor
    checkout_token TEXT    NOT NULL UNIQUE,                         -- evita registrar dos veces el mismo envío
    created_at     TEXT    NOT NULL DEFAULT (datetime('now', 'localtime'))
);
CREATE INDEX idx_orders_user ON orders(user_id);

CREATE TABLE order_items (
    id            INTEGER PRIMARY KEY AUTOINCREMENT,
    order_id      INTEGER NOT NULL REFERENCES orders(id) ON DELETE CASCADE,
    product_id    INTEGER NOT NULL REFERENCES products(id) ON DELETE RESTRICT,
    product_name  TEXT    NOT NULL,                                 -- nombre al momento de comprar
    unit_price    INTEGER NOT NULL CHECK (unit_price >= 0),         -- precio al momento de comprar
    quantity      INTEGER NOT NULL CHECK (quantity > 0),
    subtotal      INTEGER NOT NULL CHECK (subtotal = unit_price * quantity),
    UNIQUE (order_id, product_id)
);

-- ---------- Contacto ----------
CREATE TABLE contact_messages (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    name        TEXT    NOT NULL CHECK (length(name) BETWEEN 2 AND 80),
    email       TEXT    NOT NULL CHECK (length(email) BETWEEN 3 AND 120),
    subject     TEXT    NOT NULL CHECK (length(subject) BETWEEN 3 AND 120),
    message     TEXT    NOT NULL CHECK (length(message) BETWEEN 10 AND 2000),
    created_at  TEXT    NOT NULL DEFAULT (datetime('now', 'localtime'))
);
