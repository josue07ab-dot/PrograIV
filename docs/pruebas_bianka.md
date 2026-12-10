# Registro de pruebas — parte de Bianka (catálogo, historial de pedidos y modelo de datos)

Cada prueba indica los datos ficticios usados, los pasos, el resultado esperado, el resultado obtenido y la evidencia.
Las pruebas automáticas están en `tests/test_catalog.py` y `tests/test_account_orders.py` y se ejecutan con:

```powershell
python -m pytest
```

Resultado de la última ejecución: **65 pruebas aprobadas** (las 42 anteriores más 23 nuevas de esta parte).
**Antes de entregar:** repetir la ejecución en el computador de cada integrante y reemplazar la evidencia por sus propias capturas.

Datos ficticios: clientes `ana@ejemplo.com` (Ana Pérez) y `beto@ejemplo.com` (Beto Mora); administrador `admin@ejemplo.com`; los 12 productos de `scripts/seed_data.py`.

## 1. Catálogo y detalle desde SQLite

| N.º | Prueba | Pasos | Resultado esperado | Resultado obtenido | Evidencia |
|---|---|---|---|---|---|
| C-01 | Catálogo desde SQLite | Abrir `/catalog` | "Se encontraron 12 productos." | Aprobada | `test_catalogo_completo` |
| C-02 | Búsqueda sin tildes ni mayúsculas | `/catalog?q=AUDIFONOS` | 2 productos | Aprobada | `test_busqueda_sin_tildes_ni_mayusculas` |
| C-03 | Filtro por categoría | `/catalog?category=peripherals` | 4 productos | Aprobada | `test_filtro_por_categoria` |
| C-04 | Búsqueda y categoría combinadas | `/catalog?q=cargador&category=charging` | 1 producto: Cargador de pared 67 W USB-C | Aprobada | `test_busqueda_y_categoria_combinadas` |
| C-05 | Categoría inexistente | `/catalog?category=no-existe` | Se ignora y se muestran los 12 productos | Aprobada | `test_categoria_inexistente_se_ignora_y_muestra_todo` |
| C-06 | Sin resultados | `/catalog?q=xyz` | Aviso "No hay productos que coincidan" | Aprobada | `test_busqueda_sin_resultados_muestra_aviso` |
| C-07 | Texto malicioso en la búsqueda | `/catalog?q=' OR 1=1 --<script>alert(1)</script>` | Respuesta 200, 0 productos, el script no aparece | Aprobada | `test_texto_malicioso_no_rompe_la_consulta_ni_se_ejecuta` |
| C-08 | Detalle con marca y compatibilidad | Abrir `/product/5` | Marca Anker, Compatibilidad y ₡14 900 | Aprobada | `test_detalle_muestra_dato_particular` |
| C-09 | Producto inexistente | `/product/999`, `/product/abc`, `/product/-1` | 404 con la página "No encontramos lo que buscás" | Aprobada | `test_producto_inexistente_da_404`, `test_url_de_producto_no_numerica_da_404` |
| C-10 | Producto inactivo | Desactivar el producto 1 y abrir `/product/1`, `/catalog`, `/catalog?q=tune`, `/` | 404 y no aparece en ninguna lista (11 productos) | Aprobada | `test_producto_inactivo_no_se_muestra`, `test_producto_inactivo_no_aparece_en_busqueda_ni_en_inicio` |
| C-11 | Producto agotado | Cliente abre `/product/4` | "Agotado" y no hay formulario para agregar | Aprobada | `test_detalle_agotado_no_permite_agregar` |
| C-12 | Agregar al carrito según el rol | Visitante y cliente abren `/product/5` | Visitante: invitación a iniciar sesión; cliente: formulario | Aprobada | `test_detalle_con_existencias_ofrece_agregar_solo_al_cliente` |
| C-13 | Galería y crédito de fotos | Abrir `/product/1` y `/product/11` | Producto 1: "foto 1 de 2" y crédito de Valentina Tamayo; producto 11: sin miniaturas | Aprobada | `test_detalle_muestra_galeria_y_credito_de_la_foto` |
| C-14 | Datos iniciales | Revisar los 12 productos cargados | Ids 1 a 12, precios > 0, existencias ≥ 0, marca y compatibilidad completas, al menos una foto, 4 destacados, único agotado: id 4 | Aprobada | `test_semilla_tiene_datos_coherentes` |

## 2. Historial de pedidos en Mi cuenta

| N.º | Prueba | Pasos | Resultado esperado | Resultado obtenido | Evidencia |
|---|---|---|---|---|---|
| H-01 | Datos del cliente | Ana abre `/account` | Se ven su nombre y su correo | Aprobada | `test_mi_cuenta_muestra_nombre_y_correo` |
| H-02 | Historial vacío | Ana sin pedidos abre `/account` | "Todavía no tenés pedidos" y botón Ir al catálogo | Aprobada | `test_historial_vacio_muestra_aviso` |
| H-03 | Historial con pedidos | Ana con dos pedidos abre `/account` | Números TA-, totales ₡25 800 y ₡40 400, 4 artículos, estado Confirmado, enlace al detalle | Aprobada | `test_historial_lista_los_pedidos_con_total_y_estado` |
| H-04 | Orden | Ana con dos pedidos | El más reciente aparece primero | Aprobada | `test_historial_muestra_primero_el_pedido_mas_reciente` |
| H-05 | Solo pedidos propios | Ana y Beto con un pedido cada uno; Ana abre `/account` | No aparece el pedido ni el total de Beto | Aprobada | `test_historial_no_muestra_pedidos_de_otro_cliente` |
| H-06 | Compra real en el historial | Ana agrega 2 mouse, finaliza la compra y abre `/account` | Aparece TA-000001 con ₡25 800 | Aprobada | `test_compra_real_aparece_en_el_historial` |
| H-07 | Detalle propio | Ana abre `/account/orders/<id>` | Productos, total ₡40 700 y datos de entrega | Aprobada | `test_detalle_de_pedido_propio` |
| H-08 | Precio de la compra | Cambiar nombre y precio del producto después de comprar | El detalle conserva el nombre y el precio de la compra | Aprobada | `test_detalle_conserva_nombre_y_precio_de_la_compra` |
| H-09 | Pedido de otro cliente | Ana abre el pedido de Beto | 404, sin datos de Beto | Aprobada | `test_pedido_de_otro_cliente_da_404` |
| H-10 | No revelar si existe | Ana abre un pedido ajeno y uno inexistente | Misma respuesta 404 en ambos | Aprobada | `test_pedido_ajeno_e_inexistente_responden_igual` |
| H-11 | Id inválido | `/account/orders/abc` y `/account/orders/-1` | 404 | Aprobada | `test_id_de_pedido_no_numerico_da_404` |
| H-12 | Visitante | Abrir `/account` y un pedido sin sesión | Redirección a `/login` | Aprobada | `test_visitante_debe_ingresar` |
| H-13 | Administrador | Administrador abre `/account` y un pedido | 403 | Aprobada | `test_administrador_no_entra_a_mi_cuenta` |
| H-14 | Cliente desactivado | Desactivar a Ana con la sesión abierta y abrir `/account` | Redirección a `/login` | Aprobada | `test_cliente_desactivado_con_sesion_abierta_deja_de_ver_pedidos` |
| H-15 | Texto malicioso | Pedido con `<script>` en nombre, dirección y producto | Se muestra escapado, no se ejecuta | Aprobada | `test_texto_malicioso_en_el_pedido_se_muestra_sin_ejecutarse` |

## 3. Navegación adaptable (390, 820 y 1280 px)

| N.º | Prueba | Pasos | Resultado esperado | Resultado obtenido | Evidencia |
|---|---|---|---|---|---|
| R-01 | Marcado adaptable | Abrir `/`, `/catalog`, `/product/5` y `/account` | Etiqueta viewport, menú que se pliega y cuadrícula `row-cols-1 row-cols-sm-2 row-cols-lg-3 row-cols-xl-4` | Aprobada | `test_paginas_declaran_vista_adaptable_y_cuadricula_responsive` |
| R-02 | Sin desplazamiento horizontal | Abrir catálogo, detalle, Mi cuenta y detalle de pedido con el navegador a 390, 820 y 1280 px | El ancho del documento no supera el de la ventana | Aprobada en las 12 combinaciones | `docs/capturas/` |

Capturas incluidas en `docs/capturas/` (catálogo, detalle, Mi cuenta y detalle de pedido, en móvil de 390 px, tableta de 820 px y escritorio de 1280 px). Se tomaron con una base de prueba y pedidos ficticios; para el informe conviene tomarlas de nuevo en el computador propio.
