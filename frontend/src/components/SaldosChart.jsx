import { Bar, BarChart, CartesianGrid, ResponsiveContainer, Tooltip, XAxis, YAxis } from 'recharts';
import { datosSaldosPorMes } from '../lib/saldosPorMes';

const AMBAR = '#f59e0b';

function TooltipSaldo({ active, payload, label }) {
  if (!active || !payload?.length) return null;
  const { saldo, reservas } = payload[0].payload;
  return (
    <div style={{
      backgroundColor: '#1e293b',
      border: '1px solid #334155',
      padding: '10px 15px',
      borderRadius: '8px',
      boxShadow: '0 10px 15px -3px rgba(0, 0, 0, 0.3)',
    }}>
      <p style={{ color: '#94a3b8', margin: 0, fontSize: '12px', textTransform: 'uppercase' }}>{label}</p>
      <p style={{ color: AMBAR, margin: 0, fontWeight: 'bold', fontSize: '16px' }}>${saldo.toLocaleString('es-AR')}</p>
      <p style={{ color: '#94a3b8', margin: 0, fontSize: '12px' }}>{reservas} {reservas === 1 ? 'reserva' : 'reservas'} con saldo</p>
    </div>
  );
}

// Saldos pendientes de liquidar por mes del evento (reservas confirmadas). Mismo estilo que IncomeChart.
export default function SaldosChart({ saldosPorMes }) {
  const data = datosSaldosPorMes(saldosPorMes);

  if (data.length === 0) {
    return <p className="saldos-chart-vacio">No hay saldos pendientes de cobro.</p>;
  }

  return (
    <div style={{ width: '100%', height: 300, marginTop: '20px' }}>
      <ResponsiveContainer width="100%" height="100%">
        <BarChart data={data} margin={{ top: 10, right: 10, left: 0, bottom: 0 }}>
          <defs>
            <linearGradient id="barGradientSaldos" x1="0" y1="0" x2="0" y2="1">
              <stop offset="0%" stopColor={AMBAR} stopOpacity={1} />
              <stop offset="100%" stopColor="#b45309" stopOpacity={0.8} />
            </linearGradient>
          </defs>
          <CartesianGrid strokeDasharray="3 3" vertical={false} stroke="#334155" opacity={0.5} />
          <XAxis dataKey="name" axisLine={false} tickLine={false} tick={{ fill: '#94a3b8', fontSize: 13, fontWeight: 500 }} dy={10} />
          <YAxis axisLine={false} tickLine={false} tick={{ fill: '#94a3b8', fontSize: 12 }} tickFormatter={(value) => `$${value / 1000}k`} />
          <Tooltip content={<TooltipSaldo />} cursor={{ fill: 'rgba(255, 255, 255, 0.05)' }} />
          <Bar dataKey="saldo" fill="url(#barGradientSaldos)" radius={[6, 6, 0, 0]} maxBarSize={35} />
        </BarChart>
      </ResponsiveContainer>
    </div>
  );
}
