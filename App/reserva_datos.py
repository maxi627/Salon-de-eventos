"""Datos que arman las rutas de reservas. Funciones puras para poder probarlas sin la app completa."""
from marshmallow import ValidationError

from app.turnos import HORARIOS, NOMBRES

# Turnos que se pueden señar desde el sitio (el completo se carga sólo desde el panel)
TURNOS_ONLINE = ("dia", "noche")
CONSTANCIA_PRECIO_NOCHE = "El cliente confirmó al reservar online que acordó el precio del turno noche por WhatsApp."
_VERDADERO = ("1", "true", "on")


def datos_reserva_online(form, fecha_id, user_id) -> dict:
    """
    Datos de la reserva que un cliente pide desde el sitio: turno día, o turno noche si confirmó que ya
    acordó el precio por WhatsApp (queda la constancia en las observaciones). Lanza ValidationError si
    el turno no se puede señar online o falta esa confirmación.
    """
    turno = form.get('turno') or 'dia'
    if turno not in TURNOS_ONLINE:
        raise ValidationError({'turno': [f"El turno {turno} no se puede reservar desde el sitio."]})
    observaciones = None
    if turno == 'noche':
        if str(form.get('precio_noche_acordado', '')).lower() not in _VERDADERO:
            raise ValidationError({'precio_noche_acordado': [
                "Tenés que confirmar que ya acordaste el precio del turno noche por WhatsApp."]})
        observaciones = CONSTANCIA_PRECIO_NOCHE
    datos = {
        'fecha_id': int(fecha_id),
        'usuario_id': user_id,
        'comprobante_url': 'procesando...',
        'estado': 'pendiente',
        'turno': turno,
        'cantidad_personas': form.get('cantidad_personas', 40),
        # El horario lo define el turno; no se aceptan horarios mandados desde el sitio
        'hora_inicio': None,
        'hora_fin': None,
    }
    if observaciones:
        datos['observaciones'] = observaciones
    return datos


def horarios_del_contrato(reserva) -> dict:
    """Horario pactado para el contrato: el cargado en la reserva o, si falta, el de su turno."""
    turno = reserva.turno or 'dia'
    desde, hasta = HORARIOS[turno]
    inicio = reserva.hora_inicio or desde
    fin = reserva.hora_fin or hasta
    return {
        'hora_inicio': inicio.strftime('%H:%M'),
        'hora_fin': fin.strftime('%H:%M'),
        'turno_nombre': NOMBRES[turno],
    }
