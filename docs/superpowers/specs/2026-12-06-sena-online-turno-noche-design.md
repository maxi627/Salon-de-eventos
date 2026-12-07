# Seña online del turno noche: diseño

Fecha: 2026-12-06. Se apoya en el diseño de turnos (`2026-11-22-turnos-dia-noche-design.md`).

## Para qué

Hasta ahora la noche solo se consultaba por WhatsApp, y el sitio no la dejaba reservar. El problema es que
así el cliente nunca acepta el contrato. El objetivo es que cualquiera pueda **señar la noche desde el
sitio**, igual que el día:

1. aceptar el contrato;
2. transferir la seña;
3. subir el comprobante.

Así queda registrada la aceptación del contrato.

El **precio de la noche se sigue acordando antes por WhatsApp**. El sitio tiene que dejarlo muy claro y
pedir una confirmación explícita.

## Decisiones del dueño

- **Abierta a cualquiera:** cualquier persona puede señar una noche libre desde el calendario. No hace
  falta que el administrador la habilite antes.
- **Seña sugerida:** al llegar al paso del comprobante, el sitio sugiere una seña de **$50.000** para la
  noche.
- **Aviso y casilla:** el sitio muestra un aviso destacado de que el precio de la noche se habla antes por
  privado (WhatsApp). Además pide una **casilla obligatoria**, "Ya acordé el precio del turno noche por
  WhatsApp", sin la cual no se avanza. Que la tildó queda registrado en la reserva.

## Objetivos

1. El resumen de la fecha, cuando la noche está libre, ofrece **"Señar la noche"** y además el botón para
   consultar el precio por WhatsApp.
2. La página de reserva (`/reservar/:fecha`) sirve para los dos turnos. Con `?turno=noche`:
   - valida que la noche esté libre;
   - muestra los textos de la noche;
   - sugiere la seña de $50.000;
   - pide la casilla.
3. El servidor acepta `turno` en la reserva online, pero solo `dia` o `noche`. Un pedido de turno noche sin
   la casilla se rechaza.
4. La reserva queda pendiente, como hoy. El administrador carga el precio acordado al confirmarla, y ahí le
   llega al cliente el contrato definitivo con turno y horario.

## Fuera de alcance

- Reservar online el turno completo: sigue siendo solo desde el panel.
- Mostrar un precio de la noche en el sitio.
- Validar que la seña transferida sea $50.000: es una sugerencia, y el administrador revisa el comprobante.
- Que el administrador habilite o invite a cada cliente.

## Lo que no puede pasar

- Que alguien seña la noche sin ver el aviso del precio, o sin tildar la casilla. Esto incluye manipular
  el pedido: el servidor exige la casilla para el turno noche.
- Que una reserva online quede como `completo`, o con un turno inválido.
- Que la reserva de noche tome un turno que ya está ocupado. El servidor valida el turno pedido, como
  hoy.
- Que el turno día se rompa: sus textos, su seña del 30% y su validación quedan igual.

## Enfoques

- **Elegido: la misma página de reserva con el turno como parámetro.** Los mismos pasos (contrato, seña,
  comprobante). Para la noche cambian los textos, la seña sugerida y se agrega la casilla. Se reusa el
  caso "fecha sin precio" que la página ya tenía.
- **Descartado: una página aparte para la noche.** Duplica el contrato, la subida del comprobante y la
  validación, y las dos versiones se desalinearían con el tiempo.
- **Variante considerada: solo el aviso, sin casilla.** El dueño eligió aviso más casilla obligatoria,
  porque la casilla obliga a leerlo y deja constancia.

## Diseño

### Calendario público (`ResumenFecha`)

En el bloque **Noche**, cuando está libre, aparece:

- el texto "Libre · el precio se acuerda por WhatsApp";
- el botón principal **"Señar la noche"**, que lleva a `/reservar/<fecha>?turno=noche` (pasando por el
  login si hace falta, como el día);
- el botón secundario **"Consultar precio por WhatsApp"**, con el mismo mensaje armado de hoy.

### Página de reserva (`confirmacion.jsx`)

- Lee `turno` de la consulta. Solo vale `noche`; cualquier otro valor se toma como `dia`.
- **Validación:**
  - turno día: igual que hoy (`estado == 'disponible'`);
  - turno noche: la fecha tiene que estar en rango, no ser domingo y tener `estado_noche == 'disponible'`.
    El día puede estar ocupado.
  - Si no es válida, muestra la pantalla de "no se puede reservar" y el botón para elegir otra fecha.
- **Login:** la redirección conserva `?turno=noche`.
- **Encabezado:** muestra el turno y su horario, por ejemplo "Sábado 20 de diciembre · Noche (20:30 a
  4:30 hs)".
- **Paso 1 (contrato):** igual para los dos turnos.
- **Paso 2 (seña), en el turno noche:**
  - **Aviso destacado:** "El precio del turno noche se acuerda antes por WhatsApp. Es muy importante que lo
    hayas hablado con nosotros antes de señar." Lleva el botón de WhatsApp.
  - **Seña:** "Seña sugerida $50.000", en lugar del 30%.
  - **Casilla obligatoria:** "Ya acordé el precio del turno noche por WhatsApp". Sin tildarla, el botón
    "Enviar comprobante" queda deshabilitado.
- **Paso 3:** el texto de confirmación nombra el turno.
- **Envío:** el formulario manda `turno=noche` y `precio_noche_acordado=1`.

### Servidor (`POST /reserva/solicitar`)

`datos_reserva_online(form, fecha_id, user_id)`:

- `turno` admite `'dia'` (también si viene vacío) o `'noche'`. `completo` o cualquier otro valor da 422.
- Si el turno es `noche` y `precio_noche_acordado` no es verdadero, da 422 con el mensaje "Tenés que
  confirmar que ya acordaste el precio del turno noche por WhatsApp."
- Los horarios del sitio se siguen ignorando, así que el contrato usa los del turno.
- Para la noche, `observaciones` empieza con "El cliente confirmó al reservar online que acordó el precio
  del turno noche por WhatsApp." Esa es la constancia.

La validación del turno libre ya la hace `ReservaService.add` con `validar_turno_disponible`.

### Constantes

- `SENA_NOCHE_SUGERIDA = 50000` en `frontend/src/content/salon.js`. Es el único lugar que hay que tocar
  para cambiar el monto.
- El manual del asistente repite el monto.

### Notificaciones y panel

- El aviso de Telegram de una reserva nueva incluye el turno.
- El panel no cambia:
  - la reserva de noche llega pendiente, con valor 0 y la insignia "Noche";
  - el administrador carga el precio acordado y la confirma.

### Mis reservas

Cada reserva muestra el turno y su horario. Con el cambio, un cliente puede tener una reserva de noche, y
tiene que poder distinguirla. Esto estaba pendiente desde la revisión de los turnos.

### Asistente del chat

El manual se actualiza:

- el turno noche **también se puede señar desde el sitio**;
- antes hay que acordar el precio por WhatsApp;
- la seña sugerida es de $50.000;
- se sigue ofreciendo el WhatsApp para hablar el precio.

## Pruebas

- **Backend** (pytest, sobre `reserva_datos.py` puro):
  - noche con la casilla: turno `noche` y la constancia en las observaciones;
  - noche sin la casilla: error;
  - turno `completo`: error;
  - turno vacío: `dia`.
- **Frontend** (vitest), sobre la lógica pura que se extraiga:
  - qué turno toma la página según la consulta;
  - cuándo una fecha es reservable para la noche.
- **De punta a punta** en Docker local:
  - una reserva online de noche con la casilla queda pendiente y en turno noche;
  - sin la casilla da 422;
  - la noche ocupada da 409.
- **Capturas** a 1366 y 390 px del resumen, del paso 2 de la noche (aviso, seña sugerida y casilla) y de
  Mis reservas.

## Decisiones mías (para revisar)

- El botón principal de la noche dice "Señar la noche", y el de WhatsApp queda como secundario.
- La constancia de la casilla se guarda en `observaciones` y no en una columna nueva. Lo lee el
  administrador, y alcanza.
- El turno completo sigue sin poder reservarse online.
- "Mis reservas" pasa a mostrar el turno y el horario.

## Lo que queda a criterio de quien lo construya

- El estilo exacto del aviso destacado. Tiene que verse en el paso 2 sin hacer scroll, a 390 px.
- Los nombres internos, siguiendo los del proyecto.
