import { useState } from 'react';
import { useNavigate, useSearchParams } from 'react-router-dom';
import Calendario from '../components/sitio/Calendario';
import ResumenFecha from '../components/sitio/ResumenFecha';
import '../components/sitio/calendario.css';
import Button from '../components/ui/Button';
import { useFechas } from '../hooks/useFechas';
import { useFeriados } from '../hooks/useFeriados';
import { esElegible, hoyLocal } from '../lib/fechas';
import { rutaReserva } from '../lib/reservaOnline';
import { sesionValida } from '../lib/sesion';

function mesDe(texto) {
  const [anio, mes] = texto.split('-').map(Number);
  return { anio, mes: mes - 1 };
}

function Reservas() {
  const navigate = useNavigate();
  const [params, setParams] = useSearchParams();
  const { porDia, isLoading, isError, refetch } = useFechas();
  const feriados = useFeriados();
  const hoy = hoyLocal();

  const pedida = params.get('fecha');
  // Una fecha inválida, pasada, de domingo o con los dos turnos tomados en la URL se ignora sin error.
  // Mientras cargan las fechas no se sabe si está ocupada: recién después se acepta.
  const seleccionada = !isLoading && !isError && pedida && esElegible(pedida, porDia[pedida], hoy) ? pedida : null;

  const [mes, setMes] = useState(() => mesDe(pedida && esElegible(pedida, undefined, hoy) ? pedida : hoy));

  const cambiarMes = (desplazamiento) => {
    setMes(({ anio, mes: m }) => {
      const fecha = new Date(anio, m + desplazamiento, 1);
      return { anio: fecha.getFullYear(), mes: fecha.getMonth() };
    });
  };

  const seleccionar = (texto) => setParams({ fecha: texto }, { replace: true });

  const reservar = (turno = 'dia') => {
    const destino = rutaReserva(seleccionada, turno);
    if (sesionValida(localStorage.getItem('authToken'))) navigate(destino);
    else navigate(`/login?volver=${encodeURIComponent(destino)}`);
  };

  return (
    <div className="sv-contenedor sv-reservar">
      <header className="sv-reservar__encabezado">
        <h1>Elegí la fecha</h1>
        <p>
          De lunes a sábado, hasta 90 días adelante. El precio que ves es para el turno de día y hasta 40 personas.
        </p>
      </header>

      <div className="sv-reservar__cuerpo">
        {isError ? (
          <div className="sv-tarjeta sv-reservar__error" role="alert">
            <p>No pudimos cargar el calendario.</p>
            <Button variant="secundario" onClick={() => refetch()}>Reintentar</Button>
          </div>
        ) : (
          <Calendario
            porDia={porDia}
            feriados={feriados}
            hoy={hoy}
            mes={mes}
            onCambiarMes={cambiarMes}
            seleccionada={seleccionada}
            onSeleccionar={seleccionar}
            cargando={isLoading}
          />
        )}

        <aside className="sv-reservar__lateral">
          {seleccionada ? (
            <ResumenFecha fecha={seleccionada} info={porDia[seleccionada]} feriado={feriados[seleccionada]} hoy={hoy} onReservar={() => reservar('dia')} onReservarNoche={() => reservar('noche')} />
          ) : (
            <div className="sv-reservar__ayuda">
              <p><strong>Tocá un día libre</strong> para ver el precio y la seña.</p>
              <p>La luna marca las noches libres (20:30 a 4:30). La noche se cotiza según el tipo de fiesta: escribinos por WhatsApp y te pasamos el precio enseguida. Después la señás acá.</p>
              <p>La seña es el 30% del precio estimado y se paga por transferencia.</p>
            </div>
          )}
        </aside>
      </div>
    </div>
  );
}

export default Reservas;
