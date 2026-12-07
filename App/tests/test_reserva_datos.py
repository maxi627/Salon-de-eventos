from datetime import time
from types import SimpleNamespace

import pytest
from marshmallow import ValidationError

from app.reserva_datos import datos_reserva_online, horarios_del_contrato


def _reserva(turno, hora_inicio=None, hora_fin=None):
    return SimpleNamespace(turno=turno, hora_inicio=hora_inicio, hora_fin=hora_fin)


def test_contrato_usa_horario_del_turno_si_no_hay():
    assert horarios_del_contrato(_reserva("noche")) == {"hora_inicio": "20:30", "hora_fin": "04:30", "turno_nombre": "Noche"}
    assert horarios_del_contrato(_reserva("dia")) == {"hora_inicio": "11:00", "hora_fin": "19:00", "turno_nombre": "Día"}
    assert horarios_del_contrato(_reserva(None))["turno_nombre"] == "Día"


def test_contrato_respeta_horario_cargado():
    datos = horarios_del_contrato(_reserva("completo", time(12, 0), time(0, 0)))
    assert datos == {"hora_inicio": "12:00", "hora_fin": "00:00", "turno_nombre": "Completo"}


CONSTANCIA = "El cliente confirmó al reservar online que acordó el precio del turno noche por WhatsApp."
MENSAJE_CASILLA = "Tenés que confirmar que ya acordaste el precio del turno noche por WhatsApp."


def test_reserva_online_de_dia_por_defecto():
    for form in ({}, {"turno": ""}, {"turno": "dia"}):
        datos = datos_reserva_online(form, fecha_id="12", user_id=7)
        assert datos["turno"] == "dia"
        assert datos["fecha_id"] == 12 and datos["usuario_id"] == 7
        assert datos["estado"] == "pendiente" and datos["comprobante_url"] == "procesando..."
        assert not datos.get("observaciones")
        assert datos["hora_inicio"] is None and datos["hora_fin"] is None


def test_reserva_online_de_noche_con_casilla():
    form = {"turno": "noche", "precio_noche_acordado": "1", "hora_inicio": "20:30", "hora_fin": "04:30"}
    datos = datos_reserva_online(form, fecha_id=5, user_id=7)
    assert datos["turno"] == "noche"
    assert datos["observaciones"].startswith(CONSTANCIA)
    # los horarios no se toman del sitio: el contrato usa los del turno
    assert datos["hora_inicio"] is None and datos["hora_fin"] is None
    for valor in ("true", "on"):
        assert datos_reserva_online({"turno": "noche", "precio_noche_acordado": valor}, 5, 7)["turno"] == "noche"


def test_reserva_online_de_noche_sin_casilla_falla():
    for form in ({"turno": "noche"}, {"turno": "noche", "precio_noche_acordado": "0"}):
        with pytest.raises(ValidationError) as err:
            datos_reserva_online(form, fecha_id=5, user_id=7)
        assert MENSAJE_CASILLA in str(err.value.messages)


def test_reserva_online_no_acepta_completo_ni_otros():
    for turno in ("completo", "tarde"):
        with pytest.raises(ValidationError):
            datos_reserva_online({"turno": turno, "precio_noche_acordado": "1"}, fecha_id=5, user_id=7)


def test_reserva_online_sin_cantidad_usa_40():
    assert datos_reserva_online({}, fecha_id=3, user_id=1)["cantidad_personas"] == 40
