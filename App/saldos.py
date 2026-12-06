"""Saldos pendientes de liquidar agrupados por mes del evento (gráfico de Contabilidad)."""


def saldos_por_mes(reservas) -> list:
    """
    [{'mes': 'YYYY-MM', 'saldo': float, 'reservas': int}] ordenado por mes, solo con los meses que tienen
    algo por cobrar. Cuentan las reservas confirmadas con saldo positivo; un saldo a favor (pagaron de
    más o falta cargar el precio) no resta, para no esconder lo que falta cobrar en ese mes.
    """
    por_mes = {}
    for reserva in reservas:
        if reserva.estado != "confirmada" or reserva.fecha is None:
            continue
        saldo = float(reserva.saldo_restante or 0)
        if saldo <= 0:
            continue
        mes = reserva.fecha.dia.strftime("%Y-%m")
        datos = por_mes.setdefault(mes, {"mes": mes, "saldo": 0.0, "reservas": 0})
        datos["saldo"] += saldo
        datos["reservas"] += 1
    return [por_mes[mes] for mes in sorted(por_mes)]
