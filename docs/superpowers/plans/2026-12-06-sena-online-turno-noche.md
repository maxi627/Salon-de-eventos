# Seña online del turno noche: plan de implementación

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Que cualquiera pueda señar el turno noche desde el sitio: aceptar el contrato, transferir la seña sugerida de $50.000 y subir el comprobante. Antes, un aviso le recuerda que el precio se acuerda por WhatsApp, y una casilla obligatoria le pide confirmarlo.

**Architecture:** Se reusa la página `/reservar/:fecha` con `?turno=noche`.
- **Lógica pura del frontend:** `lib/reservaOnline.js` decide qué turno toma la página y si la fecha se puede reservar en ese turno.
- **Servidor:** `datos_reserva_online` (`App/reserva_datos.py`) valida el turno (`dia` o `noche`) y exige la casilla para la noche. La validación del turno libre ya existe en `ReservaService.add`.

**Tech Stack:** Flask + marshmallow (`ValidationError`), React 19 + Vite, vitest, pytest, Playwright (`playwright-core` + Edge).

**Spec:** `docs/superpowers/specs/2026-12-06-sena-online-turno-noche-design.md`

## Global Constraints

- **Turno de la reserva online:** solo `'dia'` (también si viene vacío) o `'noche'`. Cualquier otro valor, `completo` incluido, da 422.
- **Casilla:** la noche exige `precio_noche_acordado` verdadero (`'1'`, `'true'` u `'on'`). Si falta, 422 con el mensaje "Tenés que confirmar que ya acordaste el precio del turno noche por WhatsApp."
- **Constancia:** las observaciones de una reserva online de noche empiezan con "El cliente confirmó al reservar online que acordó el precio del turno noche por WhatsApp."
- **Seña sugerida:** `SENA_NOCHE_SUGERIDA = 50000`, en `frontend/src/content/salon.js`.
- **Textos de la página:**
  - aviso: "El precio del turno noche se acuerda antes por WhatsApp. Es muy importante que lo hayas hablado con nosotros antes de señar.";
  - casilla: "Ya acordé el precio del turno noche por WhatsApp".
- **Turno día:** no cambia nada (seña del 30% y textos actuales).
- **Fechas:** siempre como texto local `YYYY-MM-DD`. Nada de `toISOString().slice`.
- **Tests:**
  - backend: `PYTHONPATH=. App/venv/Scripts/python.exe -m pytest App/tests -q -p no:cacheprovider`;
  - frontend: `npx vitest run`, desde `frontend/`.
- **Commits:** sin `Co-Authored-By`. Los archivos nuevos del backend se agregan con `git update-index --add App/...`.

## Review Focus

1. Un pedido online de noche sin la casilla da 422 y no deja un archivo de comprobante huérfano en `uploads`. Por eso `datos_reserva_online` se llama **antes** de `archivo.save`. (Tarea 1 y prueba de punta a punta en la tarea 4.)
2. `?turno=completo` u otro valor en la URL se toma como día: la página nunca manda `completo`. (Test en la tarea 2.)
3. Una noche libre con el día ocupado se puede reservar. Una noche ocupada con el día libre no se puede reservar como noche. (Tests en la tarea 2.)
4. El login conserva `?turno=noche`, y el cliente vuelve a la reserva de la noche. (Tarea 3 y capturas.)
5. La noche ocupada da 409 desde el servidor, por `validar_turno_disponible`. (Prueba de punta a punta en la tarea 4.)

---

### Task 1: Servidor (reserva online de noche)

**Files:**
- Modify:
  - `App/reserva_datos.py` (`datos_reserva_online`)
  - `App/routes/reserva_resource.py` (`request_by_user`: armar los datos antes de guardar el archivo)
  - `App/tasks.py` (aviso de Telegram con el turno)
- Test: `App/tests/test_reserva_datos.py`

**Interfaces:**
- Produces:
  - `datos_reserva_online(form, fecha_id, user_id) -> dict`, que ahora puede lanzar `marshmallow.ValidationError`;
  - la clave `'turno'` vale `'dia'` o `'noche'`;
  - con la noche agrega `'observaciones'` con la constancia.
- Mantiene: `'hora_inicio'` y `'hora_fin'` en `None`.

- [ ] **Step 1: Tests**
  - Reemplazar `test_reserva_online_siempre_es_de_dia` por:
    - `test_reserva_online_de_dia_por_defecto`: `{}` y `{'turno': ''}` dan `'dia'`, sin observaciones de noche.
    - `test_reserva_online_de_noche_con_casilla`: con `{'turno': 'noche', 'precio_noche_acordado': '1'}` el resultado tiene `turno == 'noche'` y las observaciones empiezan con la constancia. Los horarios siguen en `None`, aunque el formulario mande `hora_inicio='20:30'`.
    - `test_reserva_online_de_noche_sin_casilla_falla`: `{'turno': 'noche'}` y `{'turno': 'noche', 'precio_noche_acordado': '0'}` lanzan `ValidationError` con el mensaje exacto.
    - `test_reserva_online_no_acepta_completo_ni_otros`: `'completo'` y `'tarde'` lanzan `ValidationError`.
  - Mantener `test_reserva_online_sin_cantidad_usa_40`.
- [ ] **Step 2: Correr los tests.** Resultado esperado: FAIL.
- [ ] **Step 3: Implementar** en `datos_reserva_online` y en la ruta:
  - mover la llamada a `datos_reserva_online(request.form, fecha_id, user_id)` antes de `archivo.save(ruta_local)`;
  - `ValidationError` ya devuelve 422;
  - el mensaje de Telegram suma la línea `🌙 *Turno:* Noche (20:30 a 4:30)` o `☀️ *Turno:* Día (11 a 19)`, según `reserva.turno`, con `NOMBRES` y `HORARIOS` de `app.turnos`.
- [ ] **Step 4: Correr la suite del backend.** Resultado esperado: todo PASS. Después, commit: `feat(turnos): la noche se puede señar online con la casilla de precio acordado`.

### Task 2: Lógica pura del frontend

**Files:**
- Create:
  - `frontend/src/lib/reservaOnline.js`
  - `frontend/src/lib/reservaOnline.test.js`
- Modify: `frontend/src/content/salon.js` (`SENA_NOCHE_SUGERIDA`)

**Interfaces:**
- Produces:
  - `turnoDeConsulta(search: string) -> 'dia'|'noche'`: solo `turno=noche` devuelve `'noche'`.
  - `esReservableEnTurno(texto, infoApi, hoy, turno) -> boolean`:
    - `'dia'`: `esReservable(texto, infoApi, hoy)`;
    - `'noche'`: el texto es válido y `estadoNoche(texto, infoApi, hoy) === 'libre'`.
  - `rutaReserva(fecha, turno) -> string`: `/reservar/<fecha>`, más `?turno=noche` solo si es noche.

- [ ] **Step 1: Tests**
  - `turnoDeConsulta`: `'?turno=noche'` da noche; `''`, `'?turno=completo'` y `'?turno=dia'` dan día.
  - `esReservableEnTurno`, con `HOY = '2026-11-10'` y el sábado `'2026-11-14'`:
    - noche con `{estado:'reservada', estado_noche:'disponible'}` da `true`;
    - noche con `{estado:'disponible', estado_noche:'reservada'}` da `false`;
    - día con ese mismo info da `true`;
    - un domingo da `false` en los dos turnos;
    - el texto `'2026-13-01'` da `false`.
  - `rutaReserva('2026-12-20', 'noche') === '/reservar/2026-12-20?turno=noche'`, y con `'dia'` sin consulta.
- [ ] **Step 2: Correr los tests.** Resultado esperado: FAIL.
- [ ] **Step 3: Implementar.** Agregar `export const SENA_NOCHE_SUGERIDA = 50000;` a `salon.js`.
- [ ] **Step 4: Correr `npx vitest run`.** Resultado esperado: PASS. Después, commit: `feat(turnos): lógica de la reserva online por turno`.

### Task 3: Páginas (resumen, reserva y Mis reservas) y asistente

**Files:**
- Modify:
  - `frontend/src/components/sitio/ResumenFecha.jsx` y `calendario.css`
  - `frontend/src/pages/reservas.jsx`
  - `frontend/src/pages/confirmacion.jsx` y su CSS (`reserva-pasos.css`)
  - `frontend/src/pages/MisReservas.jsx` y `mis-reservas.css`
  - `App/chatbot/manual_salon.md`

**Interfaces:**
- Consumes: `turnoDeConsulta`, `esReservableEnTurno`, `rutaReserva`, `SENA_NOCHE_SUGERIDA`, `TURNOS` y `textoWhatsappNoche`.
- Produces: `ResumenFecha` recibe una prop nueva, `onReservarNoche`.

- [ ] **Step 1: Resumen y página de reservas**
  - **Bloque noche libre de `ResumenFecha`:**
    - texto "Libre · el precio se acuerda por WhatsApp";
    - botón principal "Señar la noche" (`onReservarNoche`);
    - botón secundario "Consultar precio por WhatsApp", con el `href` de hoy.
  - **`reservas.jsx`:** `reservar(turno)` navega a `rutaReserva(seleccionada, turno)`. Sin sesión, va a `/login?volver=<ruta codificada>`.
- [ ] **Step 2: Página de reserva (`confirmacion.jsx`)**
  - **Turno:** `const turno = turnoDeConsulta(useLocation().search)`.
  - **Validez inicial:** `esReservableEnTurno(dateString, undefined, hoy, turno)`. Al cargar la fecha, se exige `estado` (día) o `estado_noche` (noche) igual a `'disponible'`. Si no, el mensaje "Esta fecha ya no está disponible."
  - **Login:** la redirección usa `rutaReserva(dateString, turno)`.
  - **Encabezado:** muestra `· Noche (20:30 a 4:30 hs)` cuando es noche.
  - **Paso 2 de la noche:**
    - el aviso destacado, con el botón de WhatsApp (`textoWhatsappNoche`);
    - "Seña sugerida" con `formatoPesos(SENA_NOCHE_SUGERIDA)`;
    - la casilla obligatoria.
  - **Botón "Enviar comprobante":** deshabilitado si falta la casilla.
  - **Formulario:** agrega `turno` y `precio_noche_acordado=1`.
  - **Paso 3:** nombra el turno.
- [ ] **Step 3: Mis reservas.** Debajo del título va `Turno día · 11 a 19 hs` o `Turno noche · 20:30 a 4:30 hs`, según `reserva.turno` (`completo` usa su texto). Va en un `<p className="sv-mi-reserva__turno">`.
- [ ] **Step 4: Manual del asistente**
  - En la línea 33, la noche "se señá desde el sitio, eligiendo la fecha y 'Señar la noche'". Antes hay que acordar el precio por WhatsApp. La seña sugerida es de $50.000.
  - En la línea 35, si la noche está libre, se ofrece señarla en el sitio después de acordar el precio por WhatsApp.
  - En la línea 26, la lista de "Derivá a WhatsApp" pasa a decir "el precio de los turnos de noche".
- [ ] **Step 5: Verificar.** Correr `npx vitest run`, `npx eslint` sobre los archivos tocados y `npx vite build`, y la suite del backend. Todo tiene que dar PASS. Después, commit: `feat(sitio): señar la noche online con aviso y casilla de precio acordado`.

### Task 4: Prueba de punta a punta y capturas

- [ ] **Step 1: Docker local** (`scratchpad/carga-local`, `turnos_e2e.sh` o un script nuevo). Casos:
  - una reserva online de noche con la casilla da 201, queda `turno='noche'` y pendiente, y el estado de la noche queda pendiente;
  - sin la casilla da 422, y no queda ningún archivo nuevo en `/home/flaskapp/app/uploads`;
  - `turno=completo` da 422;
  - una noche ya tomada da 409;
  - una reserva de día sigue andando igual.
- [ ] **Step 2: Capturas en modo mock**, a 1366 y 390 px:
  - el resumen con "Señar la noche";
  - el paso 2 de la noche (aviso visible sin scroll a 390, seña sugerida, casilla, botón deshabilitado y después habilitado);
  - Mis reservas con el turno.

  Además: sin errores y sin scroll horizontal.
- [ ] **Step 3: Correr las dos suites completas.**
