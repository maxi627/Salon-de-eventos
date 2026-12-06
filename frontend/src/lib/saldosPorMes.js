const MESES = ['Ene', 'Feb', 'Mar', 'Abr', 'May', 'Jun', 'Jul', 'Ago', 'Sep', 'Oct', 'Nov', 'Dic'];

// [{ mes: 'YYYY-MM', saldo, reservas }] de la API -> barras del gráfico ({ name: 'Dic 26', saldo, reservas }).
// Lleva el año porque los meses pueden cruzar de un año al otro (diciembre, enero, febrero...).
export function datosSaldosPorMes(saldosPorMes) {
  return (saldosPorMes ?? []).map(({ mes, saldo, reservas }) => {
    const [anio, numero] = mes.split('-');
    return { name: `${MESES[Number(numero) - 1]} ${anio.slice(2)}`, saldo, reservas };
  });
}
