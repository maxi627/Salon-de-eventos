# Registro de movimientos de plata por administrador: plan de implementación

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Que cada movimiento de plata hecho desde el panel quede registrado en la base, con quién lo hizo y el monto, y que se mande una copia a Sentry Logs.

**Architecture:**
- Un modelo `Auditoria` (tabla nueva) y un módulo `App/auditoria.py` con dos partes:
  - funciones puras que arman cada registro;
  - `registrar()`, que agrega la fila a la sesión actual y deja el envío a Sentry pendiente en `session.info`.
- Dos listeners globales de SQLAlchemy:
  - `after_commit` manda lo pendiente a Sentry;
  - `after_rollback` lo descarta.
- Cada servicio o ruta que mueve plata llama a `registrar()` **antes del commit**, dentro de la misma transacción.

**Tech Stack:** Flask, SQLAlchemy (eventos de `Session`), sentry-sdk 2.38 (`enable_logs=True` y `sentry_sdk.logger`), pytest con SQLite descartable.

**Spec:** `docs/superpowers/specs/2026-12-07-auditoria-plata-design.md`

## Global Constraints

- **Acciones:** `pago_registrado`, `pago_borrado`, `reserva_creada`, `reserva_modificada`, `reserva_archivada`, `reintegro_pagado`, `gasto_registrado` y `gasto_borrado`.
- **Entidad:** `'pago'`, `'reserva'` o `'gasto'`.
- **Qué va a Sentry:** solo `admin`, `accion`, `entidad`, `entidad_id`, `monto`, `reserva_id`, `fecha_evento` y `turno`. **Ningún dato del cliente** (nombre, DNI, correo, teléfono).
- **Envío a Sentry:** después del commit; nunca si hay rollback; nunca lanza error hacia el pedido.
- **`reserva_modificada`:** solo si cambia `estado` o `valor_alquiler`.
- **Archivos nuevos del backend:** se agregan con `git update-index --add App/...`.
- **Tests:** `PYTHONPATH=. App/venv/Scripts/python.exe -m pytest App/tests -q -p no:cacheprovider`.
- **Commits:** sin `Co-Authored-By`.

## Review Focus

1. Una operación que falla después de `registrar()` y hace rollback no deja fila en `auditoria` ni manda nada a Sentry. (Test en la tarea 1.)
2. Con Sentry sin DSN, o con un error del logger, el pedido responde igual. (Test en la tarea 1.)
3. Las reservas online, que crea el cliente, no se registran como acción de un administrador. Solo `/reserva/crear` del panel genera `reserva_creada`. (Tarea 2 y prueba de punta a punta.)
4. Borrar un pago deja el monto y la reserva en `detalle`, aunque el pago ya no exista. (Tarea 2 y prueba de punta a punta.)
5. Un `PUT` de reserva que solo cambia horario u observaciones no registra nada. (Test en la tarea 1.)

---

### Task 1: Modelo, módulo de auditoría, columnas y Sentry Logs

**Files:**
- Create:
  - `App/models/auditoria.py` (y exportarlo en `App/models/__init__.py`)
  - `App/auditoria.py`
  - `App/tests/test_auditoria.py`
- Modify:
  - `App/models/pago.py` y `App/models/gasto.py` (`registrado_por_id`)
  - `App/db_arranque.py` (`COLUMNAS_NUEVAS`)
  - `App/__init__.py` (`enable_logs=True` y la instalación de los listeners)
  - `App/tests/test_columnas_nuevas.py`

**Interfaces:**
- Produces:
  - **Modelo `Auditoria`** (`__tablename__ = 'auditoria'`):
    - `id`
    - `fecha_hora` (DateTime, por defecto `datetime.utcnow`)
    - `admin_id` (FK a `persona.id`, admite nulos)
    - `admin_nombre` (String(120))
    - `accion` (String(40), con índice)
    - `entidad` (String(20))
    - `entidad_id` (Integer)
    - `monto` (Float, admite nulos)
    - `detalle` (Text con JSON)
  - **`COLUMNAS_NUEVAS`** suma:
    - `("pago", "registrado_por_id", "INTEGER", "INTEGER")`
    - `("gasto", "registrado_por_id", "INTEGER", "INTEGER")`
  - **En `app.auditoria`:**
    - `cambios_de_reserva(antes: dict, despues: dict) -> dict`: compara solo `estado` y `valor_alquiler`. Devuelve `{campo: [antes, despues]}`; vacío si no cambió ninguno.
    - `datos_de_reserva(reserva) -> dict`: `{'reserva_id', 'fecha_evento' ('YYYY-MM-DD'), 'turno', 'cliente', 'cliente_dni'}`.
    - `registrar(accion: str, entidad: str, entidad_id: int, monto, detalle: dict, admin=None) -> None`:
      - `admin` por defecto es la persona del JWT actual, o `None` sin token;
      - agrega la fila con `db.session.add`;
      - agrega a `db.session.info['auditoria_sentry']` el dict de atributos para Sentry, **sin** `cliente` ni `cliente_dni`.
    - `instalar_envio_a_sentry(session_cls) -> None`: registra `after_commit`, que envía y vacía, y `after_rollback`/`after_soft_rollback`, que vacía.
    - `enviar_a_sentry(atributos: dict, logger=None) -> None`: llama a `logger.info("Movimiento de plata: {accion}", **atributos)`; el logger por defecto es `sentry_sdk.logger`. Ignora cualquier excepción.

- [ ] **Step 1: Tests** (`test_auditoria.py`, con una app Flask y SQLite descartables como en `test_columnas_nuevas.py`, más un logger falso que guarda las llamadas)
  - `test_cambios_de_reserva_solo_estado_y_valor`:
    - el estado de `pendiente` a `confirmada` y el valor de 0 a 180000 dan los dos pares;
    - cambiar solo `hora_inicio` u `observaciones` da `{}` (Review Focus 5).
  - `test_registrar_guarda_la_fila_en_la_transaccion`: tras `registrar(...)` y `commit`, la fila tiene acción, monto, `admin_nombre` y un `detalle` JSON que incluye `cliente`.
  - `test_sentry_recibe_despues_del_commit_y_sin_datos_del_cliente`: el logger falso recibe una llamada recién después del commit, con `admin`, `accion` y `monto`, y sin `cliente` ni `cliente_dni`.
  - `test_rollback_no_guarda_ni_envia` (Review Focus 1): `registrar`, `rollback`, no hay filas y el logger no recibió nada. Un commit posterior tampoco envía lo descartado.
  - `test_error_de_sentry_no_rompe` (Review Focus 2): un logger que lanza una excepción no la propaga; el commit termina bien y la fila queda.
  - En `test_columnas_nuevas.py`, `test_agrega_registrado_por`: las tablas viejas `pago` y `gasto` reciben `registrado_por_id`. Ajustar las listas esperadas de los tests existentes.
- [ ] **Step 2: Correr los tests.** Resultado esperado: FAIL.
- [ ] **Step 3: Implementar** modelos, módulo, columnas y en `App/__init__.py`:
  - `sentry_sdk.init(..., enable_logs=True)`;
  - `instalar_envio_a_sentry(db.session)`, o la clase `Session` que use Flask-SQLAlchemy, para que aplique a la sesión de cada pedido.
- [ ] **Step 4: Correr la suite completa.** Resultado esperado: todo PASS. Después, commit: `feat(auditoria): registro de movimientos de plata y envío a Sentry Logs`.

### Task 2: Registrar cada movimiento de plata

**Files:**
- Modify:
  - `App/routes/pago_resource.py` (`add_pago`)
  - `App/services/pago_service.py` (`delete_pago`)
  - `App/services/gasto_service.py` (`add` y `delete`)
  - `App/services/reserva_services.py` (`add` con `auditar=False`, `update`, `delete` y `marcar_reintegro_pagado`)
  - `App/routes/reserva_resource.py` (`create_for_admin` pasa `auditar=True`)

**Interfaces:**
- Consumes: `registrar`, `datos_de_reserva` y `cambios_de_reserva` (tarea 1).
- `ReservaService.add(reserva, auditar: bool = False)`. Solo el alta desde el panel audita (Review Focus 3).

- [ ] **Step 1: Cambios, uno por acción** (cada registro va **antes** del commit de esa operación):
  - **`pago_registrado`:**
    - `add_pago` asigna `pago.registrado_por_id` con el administrador del token;
    - después de `db.session.add(pago)` hace `flush` y `registrar('pago_registrado', 'pago', pago.id, pago.monto, datos_de_reserva(reserva))`;
    - después, el commit que ya existe.
  - **`pago_borrado`:** en `delete_pago`, `registrar(...)` con el monto, el id del pago y `datos_de_reserva` de su reserva, **antes** de `self.repository.delete(pago)`. El repositorio hace commit (Review Focus 4).
  - **`gasto_registrado`:**
    - `GastoService.add` asigna `registrado_por_id`;
    - hace `flush`;
    - `registrar('gasto_registrado', 'gasto', id, monto, {'descripcion', 'categoria', 'fecha'})`.
  - **`gasto_borrado`:** `GastoService.delete` busca el gasto y registra con sus datos antes de borrarlo.
  - **`reserva_creada`:** `ReservaService.add(..., auditar=True)`, después del `_recalcular_turnos` (que ya hace `flush`), registra con `valor_alquiler` como monto y `{**datos_de_reserva, 'estado'}` como detalle.
  - **`reserva_modificada`:**
    - en `update`, guardar `{'estado', 'valor_alquiler'}` antes de asignar los campos;
    - después, `cambios_de_reserva`;
    - si no está vacío, registrar con el monto igual al `valor_alquiler` nuevo y `{**datos_de_reserva, 'cambios': ...}`.
  - **`reserva_archivada`:** en `delete`, registrar con `valor_alquiler` y `{**datos_de_reserva, 'estado_anterior'}`.
  - **`reintegro_pagado`:** en `marcar_reintegro_pagado`, registrar con el monto igual a lo pagado (suma de pagos) y `datos_de_reserva`.
- [ ] **Step 2: Verificar.** La suite completa tiene que dar PASS, y `py_compile` sobre los archivos tocados. Después, commit: `feat(auditoria): se registra cada movimiento de plata del panel`.

### Task 3: Prueba de punta a punta (Docker local) y verificación

- [ ] **Step 1: Prueba en `scratchpad/carga-local`** (con el DSN de Sentry vacío), como administrador:
  - crear una reserva desde el panel con valor;
  - cargar un pago y borrarlo (con `MASTER_DELETE_PASSWORD` de prueba en `test.env`);
  - modificar la reserva: horario (sin registro) y después estado y valor (con registro);
  - archivarla;
  - cargar y borrar un gasto;
  - hacer una reserva online como cliente (sin registro).
- [ ] **Step 2: Verificar** en `auditoria`:
  - exactamente las acciones esperadas, en orden, con `admin_nombre` y montos correctos;
  - `pago.registrado_por_id` y `gasto.registrado_por_id` completos;
  - 0 tracebacks en los logs.
- [ ] **Step 3: Correr la suite completa.**
