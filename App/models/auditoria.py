from dataclasses import dataclass
from datetime import datetime

from app.extensions import db


@dataclass
class Auditoria(db.Model):
    """Registro de movimientos de plata hechos desde el panel (ver app/auditoria.py). No se muestra en el sitio."""
    __tablename__ = 'auditoria'

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    fecha_hora = db.Column(db.DateTime, nullable=False, default=datetime.utcnow, index=True)
    admin_id = db.Column(db.Integer, db.ForeignKey('persona.id'), nullable=True)
    # Nombre en ese momento: el registro se sigue leyendo aunque el administrador cambie o se borre
    admin_nombre = db.Column(db.String(120), nullable=False)
    accion = db.Column(db.String(40), nullable=False, index=True)
    entidad = db.Column(db.String(20), nullable=False)
    entidad_id = db.Column(db.Integer, nullable=True)
    monto = db.Column(db.Float, nullable=True)
    detalle = db.Column(db.Text, nullable=True)  # JSON
