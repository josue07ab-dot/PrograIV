"""
TecnoAccesorios - Servicio de compra (transacción única)
--------------------------------------------------------
place_order(user_id, form_data, checkout_token) hará, dentro de
`with transaction() as db:` (app/db.py):
  1. Si ya existe un pedido con ese checkout_token, devolverlo (sin duplicar).
  2. Leer el carrito del cliente; si está vacío, rechazar.
  3. Volver a leer precio, estado y existencias de cada producto en SQLite.
  4. Si un producto está inactivo o no alcanza el stock: error -> ROLLBACK
     (el carrito queda intacto).
  5. Insertar el pedido con el total calculado aquí.
  6. Insertar el detalle con nombre y precio del momento.
  7. Descontar existencias con  UPDATE ... SET stock = stock - ? WHERE id = ? AND stock >= ?
  8. Vaciar el carrito.
  Todo se confirma junto (COMMIT) o no se guarda nada.
Responsable: Limberth Arce Orúe
"""
