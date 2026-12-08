# Registro de movimientos de plata por administrador: diseño

Fecha: 2026-12-07.

## Para qué

Ahora hay dos administradores, y el dueño quiere **controlar la plata que entra y sale**: quién cargó cada
pago de una reserva, quién borró uno, quién confirmó una reserva y con qué precio, quién cargó un gasto o
marcó un reintegro como pagado.

El registro **no se muestra en el sitio**. Se consulta fuera de la página, en Sentry, y queda guardado de
forma permanente en la base.

Las traces de Sentry no sirven para esto. Miden rendimiento, toman solo el 20% de los pedidos y no guardan
quién hizo qué ni con qué montos.

## Decisiones del dueño

- **Enfoque B:**
  - el registro se guarda en la base de datos, que es la fuente permanente y entra en el backup diario;
  - se manda una copia a **Sentry Logs** para verlo y filtrarlo cómodo.
- **Nada en la página:** ni en el sitio público ni en el panel.

## Objetivos

1. Cada pago y cada gasto guarda qué administrador lo cargó.
2. Una tabla de auditoría registra cada movimiento de plata hecho desde el panel, incluidos los borrados.
3. Cada registro de auditoría se manda también a Sentry Logs, con quién, qué, cuánto y sobre qué reserva o
   gasto.

## Fuera de alcance

- Mostrar el registro en el panel o en el sitio.
- Auditar cambios que no son plata:
  - precios y ofertas del calendario;
  - datos de usuarios;
  - altas y bajas de administradores.

  Se pueden sumar después con el mismo mecanismo.
- Registrar quién recibió físicamente la plata. El sistema registra **qué administrador la cargó** en el
  panel.
- Recuperar la historia anterior a este cambio: los pagos y gastos existentes quedan sin autor.

## Lo que no puede pasar

- Que un movimiento de plata quede hecho sin su registro, o que quede un registro de algo que no se
  guardó. El registro va en la **misma transacción** que el cambio.
- Que un borrado de pago o de gasto no deje rastro del monto borrado.
- Que se manden a Sentry datos personales de clientes (DNI, correo, teléfono, nombre). El proyecto usa
  `send_default_pii=False`. En Sentry va solo el administrador, la acción, el monto y los identificadores.
  El detalle completo queda en la base.
- Que una falla de Sentry rompa la operación. El envío a Sentry nunca lanza error hacia el pedido.
- Que se mande a Sentry un registro de algo que después se deshizo. Se envía **después del commit**.

## Enfoques

- **Elegido: B, base de datos y copia en Sentry Logs.** Permanente, entra en el backup, sobrevive a
  cambios de plan o de servicio, y Sentry da una vista cómoda sin tocar la página.
- **Descartado: A, solo Sentry Logs.** Es frágil para controlar plata: el tiempo de guardado y el cupo
  dependen del plan, y es un servicio externo.
- **Descartado: solo la base.** No habría dónde verlo sin agregarlo a la página.

## Diseño

### Datos (sin migraciones: `create_all` para la tabla nueva, `COLUMNAS_NUEVAS` para las columnas)

- `pago.registrado_por_id` y `gasto.registrado_por_id`: `INTEGER` que admite nulos y referencia a
  `persona.id`. Lo completa el alta de pagos y de gastos con el administrador del token.
- Tabla nueva `auditoria`:

  | Columna | Tipo | Contenido |
  |---|---|---|
  | `id` | | |
  | `fecha_hora` | UTC | Momento del movimiento |
  | `admin_id` | FK a `persona`, admite nulos | Administrador que lo hizo |
  | `admin_nombre` | texto | Nombre y apellido en ese momento, para que el registro se lea aunque se borre el administrador |
  | `accion` | texto | Ver la lista de abajo |
  | `entidad` | texto | `'pago'`, `'reserva'` o `'gasto'` |
  | `entidad_id` | entero | |
  | `monto` | float, admite nulos | |
  | `detalle` | texto JSON | `reserva_id`, `fecha_evento`, `turno`, el cliente (nombre y DNI), el estado anterior y el nuevo, el valor anterior y el nuevo, la descripción y la categoría del gasto, según la acción |

### Acciones registradas

| Acción | Cuándo | Monto |
|---|---|---|
| `pago_registrado` | `POST /reserva/<id>/pagos` | monto del pago |
| `pago_borrado` | `DELETE /pago/<id>` (se registra antes de borrar, con los datos del pago) | monto borrado |
| `reserva_creada` | `POST /reserva/crear` (panel) | valor del alquiler |
| `reserva_modificada` | `PUT /reserva/<id>`, solo si cambia `estado` o `valor_alquiler`, con su valor anterior y el nuevo | valor del alquiler nuevo |
| `reserva_archivada` | `DELETE /reserva/<id>` | valor del alquiler |
| `reintegro_pagado` | `PATCH /reserva/<id>/reintegro` | lo pagado por la reserva hasta ese momento, como referencia |
| `gasto_registrado` | `POST /gasto` | monto |
| `gasto_borrado` | `DELETE /gasto/<id>` | monto borrado |

### Cómo se registra

- **Un módulo nuevo,** `App/auditoria.py`:
  - una función pura arma el registro (`accion`, `entidad`, `monto`, `detalle`) y se puede probar sin la
    app;
  - una función `registrar(...)` agrega la fila a la sesión actual y deja programado el envío a Sentry
    para después del commit, con el evento `after_commit` de la sesión de SQLAlchemy;
  - si la transacción se revierte, no se envía nada.
- **El administrador** sale del token (`get_jwt_identity()`); se busca su nombre.
- **El envío a Sentry:**
  - va con `sentry_sdk.logger.info("Movimiento de plata: {accion}", ...)` y los atributos `admin`,
    `accion`, `entidad`, `entidad_id`, `monto`, `reserva_id`, `fecha_evento` y `turno`;
  - no lleva datos del cliente;
  - cualquier error se ignora, y como mucho se manda `capture_exception`.

### Sentry

- Se activan los logs en `sentry_sdk.init`, según lo que pida la versión instalada del SDK: `enable_logs=True`,
  o `LoggingIntegration(capture_sentry_logs=True)` en las versiones nuevas. Requiere sentry-sdk 2.35.0 o
  más nuevo; si la versión instalada es anterior, se sube la cota en `requirements.txt`.
- No se cambia `traces_sample_rate`.
- El dueño consulta en Sentry → **Logs**, filtrando por `accion` o por `admin`. Conviene confirmar en su
  plan cuánto tiempo guarda Sentry los logs. La base guarda todo para siempre.

### Consulta desde la base

Si hace falta un informe más largo que lo que guarda Sentry (por ejemplo, todo un año), se arma una
consulta o un CSV desde el servidor a pedido. No se construye una pantalla.

## Pruebas

- **pytest, sobre la parte pura de `auditoria.py`:** el armado de cada acción con su monto y detalle, y
  `reserva_modificada` solo cuando cambia el estado o el valor.
- **pytest, sobre el envío a Sentry:** con un logger falso, va después del commit, no va si hay rollback y
  no rompe si Sentry falla. Se prueba con una sesión SQLite descartable, como en `test_columnas_nuevas.py`.
- **Columnas y tabla:** se agregan al arrancar sobre una base vieja.
- **De punta a punta en Docker local:**
  - cargar un pago, borrarlo, confirmar una reserva con precio, cargar y borrar un gasto, marcar un
    reintegro;
  - verificar las filas de `auditoria` y que los pagos y gastos tengan `registrado_por_id`;
  - con el DSN de Sentry vacío, nada se rompe.

## Decisiones mías (para revisar)

- En Sentry va el nombre del administrador, pero no los datos del cliente. El detalle completo, con el
  cliente, queda en la base.
- `reserva_modificada` se registra solo si cambia el estado o el valor del alquiler. Editar horarios o notas
  no es plata.
- Los precios y las ofertas del calendario no se auditan por ahora.
- El reintegro registra como monto lo pagado por la reserva hasta ese momento, como referencia. El monto
  real que se devolvió no está en el sistema.

## Lo que queda a criterio de quien lo construya

- Los nombres internos.
- El formato exacto del JSON de `detalle`.
- Cómo se obtiene el administrador en cada ruta, siguiendo los decoradores existentes.
