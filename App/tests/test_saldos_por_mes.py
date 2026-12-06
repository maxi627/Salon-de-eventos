from datetime import date
from types import SimpleNamespace

from app.saldos import saldos_por_mes


def r(dia, saldo, estado="confirmada"):
    return SimpleNamespace(estado=estado, fecha=SimpleNamespace(dia=dia), saldo_restante=saldo)


def test_agrupa_por_mes_del_evento_ordenado():
    reservas = [
        r(date(2027, 1, 9), 100000),
        r(date(2026, 12, 8), 60000),
        r(date(2026, 12, 12), 150000),
        r(date(2027, 2, 20), 300000),
    ]
    assert saldos_por_mes(reservas) == [
        {"mes": "2026-12", "saldo": 210000.0, "reservas": 2},
        {"mes": "2027-01", "saldo": 100000.0, "reservas": 1},
        {"mes": "2027-02", "saldo": 300000.0, "reservas": 1},
    ]


def test_saldos_a_favor_y_en_cero_no_suman():
    reservas = [r(date(2026, 12, 24), -50000), r(date(2026, 12, 25), 0), r(date(2026, 12, 31), 600000)]
    assert saldos_por_mes(reservas) == [{"mes": "2026-12", "saldo": 600000.0, "reservas": 1}]


def test_un_mes_sin_saldo_pendiente_no_aparece():
    assert saldos_por_mes([r(date(2026, 11, 28), 0), r(date(2026, 11, 30), -1000)]) == []


def test_solo_cuentan_las_confirmadas_con_fecha():
    reservas = [
        r(date(2026, 12, 5), 90000, estado="pendiente"),
        r(date(2026, 12, 6), 90000, estado="cancelada"),
        SimpleNamespace(estado="confirmada", fecha=None, saldo_restante=5000),
        r(date(2026, 12, 7), 80000),
    ]
    assert saldos_por_mes(reservas) == [{"mes": "2026-12", "saldo": 80000.0, "reservas": 1}]


def test_sin_reservas():
    assert saldos_por_mes([]) == []
