import { describe, expect, it } from 'vitest';
import { datosSaldosPorMes } from './saldosPorMes';

describe('datosSaldosPorMes (gráfico de saldos pendientes)', () => {
  it('arma una barra por mes con etiqueta corta y año', () => {
    const datos = datosSaldosPorMes([
      { mes: '2026-12', saldo: 210000, reservas: 2 },
      { mes: '2027-01', saldo: 100000, reservas: 1 },
    ]);
    expect(datos).toEqual([
      { name: 'Dic 26', saldo: 210000, reservas: 2 },
      { name: 'Ene 27', saldo: 100000, reservas: 1 },
    ]);
  });

  it('tolera que no haya datos', () => {
    expect(datosSaldosPorMes(undefined)).toEqual([]);
    expect(datosSaldosPorMes([])).toEqual([]);
  });
});
