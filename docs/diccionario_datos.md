# Diccionario de datos — TecnoAccesorios (Avance 2)

Generado a partir de `app/schema.sql`. Base de datos SQLite con 10 tablas: las 8 del enunciado más `product_images` (galería de fotos) y `login_attempts` (intentos de acceso). Los nombres de tablas y campos del proyecto están en inglés; la columna *Equivalencia* da el nombre en español.

**Convenciones:** PK = clave primaria; FK = clave foránea (con la tabla y el campo que referencia). Los valores 0/1 representan falso/verdadero. Los precios son enteros en colones. Las fechas son texto `AAAA-MM-DD HH:MM:SS` en hora local. Con `PRAGMA foreign_keys = ON` en cada conexión (app/db.py), SQLite hace cumplir las claves foráneas.

## Equivalencia de tablas

| Tabla (proyecto) | Equivalencia (enunciado) | Contenido |
|---|---|---|
| `categories` | categorias | Categorías de la tienda (Audio, Carga y energía, Periféricos). |
| `products` | productos | Catálogo de accesorios. Dato particular del grupo: marca y compatibilidad. Se desactiva, nunca se borra. |
| `product_images` | — (extra) | Galería de 1 a 3 fotos por producto, con el crédito del autor. |
| `users` | usuarios | Cuentas de clientes y administradores. Solo se guarda el hash de la contraseña. |
| `login_attempts` | — (extra) | Intentos fallidos de acceso, para el bloqueo temporal por correo y por IP. |
| `carts` | carritos | Un carrito persistente por cliente. |
| `cart_items` | carrito_items | Productos y cantidades de cada carrito. |
| `orders` | pedidos | Pedidos confirmados, con los datos de entrega del momento de la compra. |
| `order_items` | pedido_items | Detalle de cada pedido con el nombre y el precio del momento de la compra. |
| `contact_messages` | mensajes_contacto | Mensajes enviados desde el formulario de contacto. |

## Tabla `categories` (categorias)

Categorías de la tienda (Audio, Carga y energía, Periféricos).

| Campo | Equivalencia | Tipo | Clave | Restricción | Descripción |
|---|---|---|---|---|---|
| `id` | id | INTEGER | PK | Autonumérico | Identificador de la categoría. |
| `slug` | identificador_url | TEXT | — | Obligatorio, único, 1 a 40 caracteres | Nombre corto para la URL y el filtro (?category=audio). |
| `name` | nombre | TEXT | — | Obligatorio, único, 1 a 60 caracteres | Nombre visible de la categoría. |
| `image` | imagen | TEXT | — | Obligatorio; por defecto img/placeholder.svg | Ruta de la imagen de la categoría dentro de static/. |

## Tabla `products` (productos)

Catálogo de accesorios. Dato particular del grupo: marca y compatibilidad. Se desactiva, nunca se borra.

| Campo | Equivalencia | Tipo | Clave | Restricción | Descripción |
|---|---|---|---|---|---|
| `id` | id | INTEGER | PK | Autonumérico | Identificador del producto. |
| `category_id` | categoria_id | INTEGER | FK → categories.id | Obligatorio; ON DELETE RESTRICT | Categoría a la que pertenece. No se puede borrar una categoría con productos. |
| `name` | nombre | TEXT | — | Obligatorio, 2 a 120 caracteres | Nombre del producto. |
| `description` | descripcion | TEXT | — | Obligatorio, 1 a 1000 caracteres | Descripción corta del producto. |
| `price` | precio | INTEGER | — | Obligatorio, entero ≥ 0 | Precio en colones enteros. |
| `image` | imagen | TEXT | — | Obligatorio; por defecto img/placeholder.svg | Foto principal (la primera de la galería). |
| `stock` | existencias | INTEGER | — | Obligatorio, entero ≥ 0; por defecto 0 | Unidades disponibles. La compra las descuenta. |
| `brand` | marca | TEXT | — | Obligatorio, 1 a 60 caracteres | Marca del producto (dato particular del grupo). |
| `compatibility` | compatibilidad | TEXT | — | Obligatorio, 1 a 300 caracteres | Dispositivos con los que funciona (dato particular del grupo). |
| `featured` | destacado | INTEGER | — | Obligatorio, 0 o 1; por defecto 0 | 1 = aparece en los destacados del inicio. |
| `illustrative` | ilustrativo | INTEGER | — | Obligatorio, 0 o 1; por defecto 0 | 1 = la foto es de un modelo similar, no del producto exacto. |
| `active` | activo | INTEGER | — | Obligatorio, 0 o 1; por defecto 1 | 1 = visible en la tienda; 0 = desactivado (no se borra porque puede estar en pedidos). |
| `created_at` | creado_en | TEXT | — | Obligatorio; por defecto fecha y hora local | Fecha y hora de creación. |

## Tabla `product_images` (— (extra))

Galería de 1 a 3 fotos por producto, con el crédito del autor.

| Campo | Equivalencia | Tipo | Clave | Restricción | Descripción |
|---|---|---|---|---|---|
| `id` | id | INTEGER | PK | Autonumérico | Identificador de la foto. |
| `product_id` | producto_id | INTEGER | FK → products.id | Obligatorio; ON DELETE CASCADE | Producto al que pertenece la foto. |
| `path` | ruta | TEXT | — | Obligatorio | Ruta de la imagen dentro de static/. |
| `author` | autor | TEXT | — | Obligatorio; por defecto vacío | Autor de la foto (crédito de Unsplash). |
| `source_url` | enlace_origen | TEXT | — | Obligatorio; por defecto vacío | Enlace a la foto original. |
| `position` | posicion | INTEGER | — | Obligatorio, ≥ 1; único con product_id | Orden dentro de la galería (1 = principal). |

## Tabla `users` (usuarios)

Cuentas de clientes y administradores. Solo se guarda el hash de la contraseña.

| Campo | Equivalencia | Tipo | Clave | Restricción | Descripción |
|---|---|---|---|---|---|
| `id` | id | INTEGER | PK | Autonumérico | Identificador del usuario. |
| `name` | nombre | TEXT | — | Obligatorio, 2 a 80 caracteres | Nombre del usuario. |
| `email` | correo | TEXT | — | Obligatorio, único, 3 a 120 caracteres, en minúscula y sin espacios en los extremos | Correo para ingresar. |
| `password_hash` | hash_contrasena | TEXT | — | Obligatorio | Hash scrypt con sal (Werkzeug). Nunca la contraseña. |
| `role` | rol | TEXT | — | Obligatorio, 'customer' o 'admin'; por defecto 'customer' | Rol que decide los permisos. |
| `active` | activo | INTEGER | — | Obligatorio, 0 o 1; por defecto 1 | 0 = cuenta desactivada: no puede operar. |
| `created_at` | creado_en | TEXT | — | Obligatorio; por defecto fecha y hora local | Fecha y hora de registro. |

## Tabla `login_attempts` (— (extra))

Intentos fallidos de acceso, para el bloqueo temporal por correo y por IP.

| Campo | Equivalencia | Tipo | Clave | Restricción | Descripción |
|---|---|---|---|---|---|
| `id` | id | INTEGER | PK | Autonumérico | Identificador del intento. |
| `email` | correo | TEXT | — | Obligatorio | Correo con el que se intentó ingresar (puede no existir). |
| `ip_address` | direccion_ip | TEXT | — | Obligatorio | Dirección IP desde donde se intentó. |
| `attempted_at` | intentado_en | TEXT | — | Obligatorio; por defecto fecha y hora local | Cuándo ocurrió el intento fallido. |

## Tabla `carts` (carritos)

Un carrito persistente por cliente.

| Campo | Equivalencia | Tipo | Clave | Restricción | Descripción |
|---|---|---|---|---|---|
| `id` | id | INTEGER | PK | Autonumérico | Identificador del carrito. |
| `user_id` | usuario_id | INTEGER | FK → users.id | Obligatorio, único; ON DELETE CASCADE | Cliente dueño del carrito (uno por cliente). |
| `created_at` | creado_en | TEXT | — | Obligatorio; por defecto fecha y hora local | Fecha y hora de creación. |

## Tabla `cart_items` (carrito_items)

Productos y cantidades de cada carrito.

| Campo | Equivalencia | Tipo | Clave | Restricción | Descripción |
|---|---|---|---|---|---|
| `id` | id | INTEGER | PK | Autonumérico | Identificador de la línea. |
| `cart_id` | carrito_id | INTEGER | FK → carts.id | Obligatorio; ON DELETE CASCADE; único con product_id | Carrito al que pertenece la línea. |
| `product_id` | producto_id | INTEGER | FK → products.id | Obligatorio; ON DELETE RESTRICT | Producto agregado. |
| `quantity` | cantidad | INTEGER | — | Obligatorio, entero > 0 | Unidades del producto en el carrito. |

## Tabla `orders` (pedidos)

Pedidos confirmados, con los datos de entrega del momento de la compra.

| Campo | Equivalencia | Tipo | Clave | Restricción | Descripción |
|---|---|---|---|---|---|
| `id` | id | INTEGER | PK | Autonumérico | Identificador del pedido (se muestra como TA-000001). |
| `user_id` | usuario_id | INTEGER | FK → users.id | Obligatorio; ON DELETE RESTRICT | Cliente que hizo el pedido. |
| `customer_name` | nombre_cliente | TEXT | — | Obligatorio, 3 a 80 caracteres | Nombre escrito en el formulario de compra. |
| `email` | correo | TEXT | — | Obligatorio, 3 a 120 caracteres | Correo de contacto del pedido. |
| `phone` | telefono | TEXT | — | Obligatorio, 8 a 12 caracteres | Teléfono de contacto. |
| `address` | direccion | TEXT | — | Obligatorio, 10 a 200 caracteres | Dirección de entrega. |
| `status` | estado | TEXT | — | Obligatorio; 'confirmed', 'shipped', 'delivered' o 'cancelled'; por defecto 'confirmed' | Estado del pedido (Confirmado, Enviado, Entregado, Cancelado). |
| `total` | total | INTEGER | — | Obligatorio, entero ≥ 0 | Total en colones, calculado en el servidor. |
| `checkout_token` | token_compra | TEXT | — | Obligatorio, único | Token del formulario: evita registrar dos veces el mismo envío. |
| `created_at` | creado_en | TEXT | — | Obligatorio; por defecto fecha y hora local | Fecha y hora de la compra. |

## Tabla `order_items` (pedido_items)

Detalle de cada pedido con el nombre y el precio del momento de la compra.

| Campo | Equivalencia | Tipo | Clave | Restricción | Descripción |
|---|---|---|---|---|---|
| `id` | id | INTEGER | PK | Autonumérico | Identificador de la línea. |
| `order_id` | pedido_id | INTEGER | FK → orders.id | Obligatorio; ON DELETE CASCADE; único con product_id | Pedido al que pertenece la línea. |
| `product_id` | producto_id | INTEGER | FK → products.id | Obligatorio; ON DELETE RESTRICT | Producto comprado. |
| `product_name` | nombre_producto | TEXT | — | Obligatorio | Nombre del producto al momento de comprar. |
| `unit_price` | precio_unitario | INTEGER | — | Obligatorio, entero ≥ 0 | Precio unitario al momento de comprar. |
| `quantity` | cantidad | INTEGER | — | Obligatorio, entero > 0 | Unidades compradas. |
| `subtotal` | subtotal | INTEGER | — | Obligatorio; debe ser precio_unitario × cantidad | Subtotal de la línea. |

## Tabla `contact_messages` (mensajes_contacto)

Mensajes enviados desde el formulario de contacto.

| Campo | Equivalencia | Tipo | Clave | Restricción | Descripción |
|---|---|---|---|---|---|
| `id` | id | INTEGER | PK | Autonumérico | Identificador del mensaje. |
| `name` | nombre | TEXT | — | Obligatorio, 2 a 80 caracteres | Nombre de quien escribe. |
| `email` | correo | TEXT | — | Obligatorio, 3 a 120 caracteres | Correo de respuesta. |
| `subject` | asunto | TEXT | — | Obligatorio, 3 a 120 caracteres | Asunto del mensaje. |
| `message` | mensaje | TEXT | — | Obligatorio, 10 a 2000 caracteres | Texto del mensaje. |
| `created_at` | creado_en | TEXT | — | Obligatorio; por defecto fecha y hora local | Fecha y hora de envío. |
