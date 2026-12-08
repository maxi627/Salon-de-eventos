"""
Registro de movimientos de plata hechos desde el panel: quién cargó o borró un pago, confirmó una reserva
con su precio, cargó un gasto, etc.

- La fila de `auditoria` se agrega a la sesión actual: se guarda en la MISMA transacción que el cambio, y si
  hay rollback desaparece con él.
- Además se manda una copia a Sentry Logs, recién después del commit (si hay rollback no se manda nada).
  A Sentry no van datos del cliente; el detalle completo queda en la base.
- Una falla de Sentry nunca rompe el pedido.
"""
import json

import sentry_sdk
from sqlalchemy import event

from app.extensions import db

_CLAVE_PENDIENTES = "auditoria_sentry"
_CAMPOS_RESERVA = ("estado", "valor_alquiler")
# Lo único del detalle que viaja a Sentry (sin datos del cliente)
_DETALLE_PARA_SENTRY = ("reserva_id", "fecha_evento", "turno")


def _normalizar(campo, valor):
    # El panel manda el precio como texto o como número; vacío equivale a 0
    if campo == "valor_alquiler":
        try:
            return float(valor or 0)
        except (TypeError, ValueError):
            return valor
    return valor


def cambios_de_reserva(antes: dict, despues: dict) -> dict:
    """{campo: [antes, despues]} de los campos que mueven plata (estado y valor del alquiler)."""
    cambios = {}
    for campo in _CAMPOS_RESERVA:
        viejo, nuevo = _normalizar(campo, antes.get(campo)), _normalizar(campo, despues.get(campo))
        if viejo != nuevo:
            cambios[campo] = [viejo, nuevo]
    return cambios


def datos_de_reserva(reserva) -> dict:
    usuario = getattr(reserva, "usuario", None)
    fecha = getattr(reserva, "fecha", None)
    return {
        "reserva_id": reserva.id,
        "fecha_evento": fecha.dia.isoformat() if fecha is not None else None,
        "turno": getattr(reserva, "turno", None) or "dia",
        "cliente": f"{usuario.nombre} {usuario.apellido}" if usuario is not None else None,
        "cliente_dni": getattr(usuario, "dni", None),
    }


def _admin_del_token():
    """La persona del JWT del pedido actual, o None (sin pedido, sin token o token inválido)."""
    try:
        from flask_jwt_extended import get_jwt_identity, verify_jwt_in_request

        from app.models import Persona
        verify_jwt_in_request(optional=True)
        identidad = get_jwt_identity()
        return db.session.get(Persona, int(identidad)) if identidad is not None else None
    except Exception:
        return None


def admin_actual_id():
    admin = _admin_del_token()
    return admin.id if admin is not None else None


def registrar(accion: str, entidad: str, entidad_id, monto, detalle: dict, admin=None) -> None:
    from app.models import Auditoria

    admin = admin if admin is not None else _admin_del_token()
    db.session.add(Auditoria(
        admin_id=getattr(admin, "id", None),
        admin_nombre=f"{admin.nombre} {admin.apellido}" if admin is not None else "(sin administrador)",
        accion=accion,
        entidad=entidad,
        entidad_id=entidad_id,
        monto=float(monto) if monto is not None else None,
        detalle=json.dumps(detalle or {}, ensure_ascii=False, default=str),
    ))
    atributos = {
        "accion": accion,
        "entidad": entidad,
        "entidad_id": entidad_id,
        "monto": float(monto) if monto is not None else None,
        "admin_id": getattr(admin, "id", None),
        # Solo el nombre de pila: el completo queda en la base (no se mandan nombres completos a Sentry)
        "admin": getattr(admin, "nombre", None) or "(sin administrador)",
        **{k: (detalle or {}).get(k) for k in _DETALLE_PARA_SENTRY if (detalle or {}).get(k) is not None},
    }
    db.session.info.setdefault(_CLAVE_PENDIENTES, []).append(atributos)


def _logger_por_defecto():
    return sentry_sdk.logger


def enviar_a_sentry(atributos: dict, logger=None) -> None:
    try:
        (logger or _logger_por_defecto()).info("Movimiento de plata: {accion}", **atributos)
    except Exception:
        pass  # Sentry nunca rompe la operación


def _despues_del_commit(session):
    for atributos in session.info.pop(_CLAVE_PENDIENTES, []):
        enviar_a_sentry(atributos)


def _despues_del_rollback(session, *_):
    session.info.pop(_CLAVE_PENDIENTES, None)


def instalar_envio_a_sentry(session) -> None:
    """Engancha el envío a Sentry a la sesión (o scoped_session). Se puede llamar más de una vez."""
    for nombre, funcion in (("after_commit", _despues_del_commit),
                            ("after_rollback", _despues_del_rollback),
                            ("after_soft_rollback", _despues_del_rollback)):
        if not event.contains(session, nombre, funcion):
            event.listen(session, nombre, funcion)
