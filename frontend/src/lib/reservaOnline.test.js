import { describe, expect, it } from 'vitest';
import { esReservableEnTurno, rutaReserva, turnoDeConsulta } from './reservaOnline';

const HOY = '2026-11-10';
const SABADO = '2026-11-14';
const DOMINGO = '2026-11-15';

describe('turnoDeConsulta', () => {
  it('solo ?turno=noche elige la noche; cualquier otra cosa es el día', () => {
    expect(turnoDeConsulta('?turno=noche')).toBe('noche');
    expect(turnoDeConsulta('')).toBe('dia');
    expect(turnoDeConsulta('?turno=completo')).toBe('dia');
    expect(turnoDeConsulta('?turno=dia')).toBe('dia');
  });
});

describe('esReservableEnTurno', () => {
  it('la noche se reserva si está libre, aunque el día esté ocupado', () => {
    expect(esReservableEnTurno(SABADO, { estado: 'reservada', estado_noche: 'disponible' }, HOY, 'noche')).toBe(true);
  });

  it('una noche ocupada no se reserva, pero el día libre sí', () => {
    const info = { estado: 'disponible', estado_noche: 'reservada' };
    expect(esReservableEnTurno(SABADO, info, HOY, 'noche')).toBe(false);
    expect(esReservableEnTurno(SABADO, info, HOY, 'dia')).toBe(true);
  });

  it('domingos y textos inválidos no se reservan en ningún turno', () => {
    expect(esReservableEnTurno(DOMINGO, undefined, HOY, 'noche')).toBe(false);
    expect(esReservableEnTurno(DOMINGO, undefined, HOY, 'dia')).toBe(false);
    expect(esReservableEnTurno('2026-13-01', undefined, HOY, 'noche')).toBe(false);
  });
});

describe('rutaReserva', () => {
  it('agrega ?turno=noche solo para la noche', () => {
    expect(rutaReserva('2026-12-20', 'noche')).toBe('/reservar/2026-12-20?turno=noche');
    expect(rutaReserva('2026-12-20', 'dia')).toBe('/reservar/2026-12-20');
  });
});
