import { esReservable, esTextoValido, estadoNoche } from './fechas';

// La página /reservar/:fecha sirve para los dos turnos que se señan online: el día y la noche.
// Solo ?turno=noche elige la noche; cualquier otro valor (incluido "completo") es el día.
export function turnoDeConsulta(search) {
  return new URLSearchParams(search ?? '').get('turno') === 'noche' ? 'noche' : 'dia';
}

// La fecha se puede señar en ese turno: el día si está libre (como siempre); la noche si su turno
// está libre, aunque el día esté ocupado.
export function esReservableEnTurno(texto, infoApi, hoy, turno) {
  if (turno !== 'noche') return esReservable(texto, infoApi, hoy);
  return esTextoValido(texto) && estadoNoche(texto, infoApi, hoy) === 'libre';
}

export function rutaReserva(fecha, turno) {
  return `/reservar/${fecha}${turno === 'noche' ? '?turno=noche' : ''}`;
}
