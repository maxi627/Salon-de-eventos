import json
from datetime import date
from types import SimpleNamespace

import pytest
from flask import Flask

from app.extensions import db
from app import auditoria
from app.auditoria import cambios_de_reserva, enviar_a_sentry, instalar_envio_a_sentry, registrar

ADMIN = SimpleNamespace(id=1, nombre="Maxi", apellido="Eula")
DETALLE = {"reserva_id": 5, "fecha_evento": "2026-12-20", "turno": "noche", "cliente": "Ana Pérez", "cliente_dni": 30111222}


class LoggerFalso:
    def __init__(self, falla=False):
        self.llamadas = []
        self.falla = falla

    def info(self, mensaje, **atributos):
        if self.falla:
            raise RuntimeError("Sentry caído")
        self.llamadas.append((mensaje, atributos))


@pytest.fixture
def app_db(tmp_path, monkeypatch):
    app = Flask(__name__)
    app.config["SQLALCHEMY_DATABASE_URI"] = f"sqlite:///{tmp_path / 'auditoria.db'}"
    db.init_app(app)
    logger = LoggerFalso()
    monkeypatch.setattr(auditoria, "_logger_por_defecto", lambda: logger)
    with app.app_context():
        from app.models import Auditoria  # noqa: F401  (registra la tabla)
        db.create_all()
        instalar_envio_a_sentry(db.session)
        yield logger


def _filas():
    from app.models import Auditoria
    return Auditoria.query.order_by(Auditoria.id).all()


def test_cambios_de_reserva_solo_estado_y_valor():
    antes = {"estado": "pendiente", "valor_alquiler": 0, "hora_inicio": "11:00", "observaciones": "x"}
    despues = {"estado": "confirmada", "valor_alquiler": 180000, "hora_inicio": "11:00", "observaciones": "x"}
    assert cambios_de_reserva(antes, despues) == {"estado": ["pendiente", "confirmada"], "valor_alquiler": [0, 180000]}
    solo_horario = {**antes, "hora_inicio": "12:00", "observaciones": "y"}
    assert cambios_de_reserva(antes, solo_horario) == {}


def test_mismo_precio_como_texto_o_numero_no_es_un_cambio():
    assert cambios_de_reserva({"estado": "confirmada", "valor_alquiler": 180000.0},
                              {"estado": "confirmada", "valor_alquiler": "180000"}) == {}
    assert cambios_de_reserva({"valor_alquiler": None}, {"valor_alquiler": 0}) == {}
    assert cambios_de_reserva({"valor_alquiler": 0.0}, {"valor_alquiler": "200000"}) == {"valor_alquiler": [0.0, 200000.0]}


def test_registrar_guarda_la_fila_en_la_transaccion(app_db):
    registrar("pago_registrado", "pago", 7, 50000.0, DETALLE, admin=ADMIN)
    db.session.commit()
    [fila] = _filas()
    assert (fila.accion, fila.entidad, fila.entidad_id, fila.monto) == ("pago_registrado", "pago", 7, 50000.0)
    assert fila.admin_id == 1 and fila.admin_nombre == "Maxi Eula"
    assert json.loads(fila.detalle)["cliente"] == "Ana Pérez"


def test_sentry_recibe_despues_del_commit_y_sin_datos_del_cliente(app_db):
    logger = app_db
    registrar("pago_registrado", "pago", 7, 50000.0, DETALLE, admin=ADMIN)
    assert logger.llamadas == []  # todavía no hubo commit
    db.session.commit()
    [(mensaje, atributos)] = logger.llamadas
    assert "pago_registrado" in mensaje.format(**atributos)
    assert atributos["accion"] == "pago_registrado" and atributos["monto"] == 50000.0
    assert atributos["admin_id"] == 1 and atributos["admin"] == "Maxi"
    assert atributos["reserva_id"] == 5 and atributos["fecha_evento"] == "2026-12-20" and atributos["turno"] == "noche"
    assert "cliente" not in atributos and "cliente_dni" not in atributos
    assert "Ana" not in str(atributos) and "30111222" not in str(atributos)


def test_rollback_no_guarda_ni_envia(app_db):
    logger = app_db
    registrar("gasto_borrado", "gasto", 3, 12000.0, {"descripcion": "Luz"}, admin=ADMIN)
    db.session.rollback()
    assert _filas() == []
    db.session.commit()  # un commit posterior no manda lo descartado
    assert logger.llamadas == []


def test_error_de_sentry_no_rompe():
    enviar_a_sentry({"accion": "pago_registrado", "monto": 1.0}, logger=LoggerFalso(falla=True))


def test_error_de_sentry_en_el_commit_no_rompe(app_db, monkeypatch):
    monkeypatch.setattr(auditoria, "_logger_por_defecto", lambda: LoggerFalso(falla=True))
    registrar("pago_registrado", "pago", 8, 1000.0, {"reserva_id": 1}, admin=ADMIN)
    db.session.commit()
    assert len(_filas()) == 1


def test_sin_admin_queda_vacio(app_db):
    registrar("reserva_archivada", "reserva", 9, 0.0, {"reserva_id": 9, "fecha_evento": str(date(2026, 12, 1))})
    db.session.commit()
    [fila] = _filas()
    assert fila.admin_id is None and fila.admin_nombre == "(sin administrador)"
