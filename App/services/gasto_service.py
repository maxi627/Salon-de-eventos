from typing import List

from app.models import Gasto
from app.repositories.gasto_repository import GastoRepository
from app.auditoria import admin_actual_id, registrar
from app.extensions import db
from app.utils.decorators import transactional

class GastoService:
    def __init__(self):
        self.repository = GastoRepository()

    def get_all(self, month=None, year=None) -> List[Gasto]:
        return self.repository.get_all(month=month, year=year)

    def get_desglose_para_grafico(self, month: int, year: int) -> list:
        # 1. Le pide los datos crudos al repositorio
        agrupados = self.repository.get_agrupados_por_categoria(month, year)
        
        # 2. Aplica la lógica de negocio (colores y formato para el frontend)
        PALETA_COLORES = ['#3B82F6', '#10B981', '#F59E0B', '#EF4444', '#8B5CF6']
        desglose = []
        for index, row in enumerate(agrupados):
            color = PALETA_COLORES[index % len(PALETA_COLORES)]
            desglose.append({
                "name": row[0] or "Otros", 
                "value": float(row[1]),
                "color": color
            })
            
        return desglose

    @transactional
    def add(self, gasto: Gasto) -> Gasto:
        gasto.registrado_por_id = admin_actual_id()
        gasto = self.repository.add(gasto)
        db.session.flush()
        registrar('gasto_registrado', 'gasto', gasto.id, gasto.monto, _detalle_gasto(gasto))
        return gasto

    @transactional
    def delete(self, gasto_id: int) -> bool:
        gasto = self.repository.get_by_id(gasto_id)
        if gasto:
            registrar('gasto_borrado', 'gasto', gasto.id, gasto.monto, _detalle_gasto(gasto))
        return self.repository.delete(gasto_id)


def _detalle_gasto(gasto) -> dict:
    return {'descripcion': gasto.descripcion, 'categoria': gasto.categoria, 'fecha': gasto.fecha}