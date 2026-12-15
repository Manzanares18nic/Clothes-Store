const FORMATO_FECHA = new Intl.DateTimeFormat("es-NI", {
  dateStyle: "short",
  timeStyle: "short",
  timeZone: "America/Managua",
});

const ETIQUETAS_ESTADO: Record<string, string> = {
  pendiente: "Pendiente de anticipo",
  confirmada: "Confirmado",
  recogida: "Recogido",
  vencida: "Vencido",
  cancelada: "Cancelado",
  no_llego: "No llegó",
  disponible: "Disponible",
  apartada: "Apartada",
  vendida: "Vendida",
};

const ETIQUETAS_ORIGEN: Record<string, string> = {
  wa: "WhatsApp",
  qr: "QR",
  directo: "Directo",
  desconocido: "Desconocido",
};

export function formatearFechaHora(valor: string): string {
  const fecha = new Date(valor);
  if (Number.isNaN(fecha.getTime())) return valor;
  return FORMATO_FECHA.format(fecha);
}

export function etiquetaEstado(estado: string): string {
  return ETIQUETAS_ESTADO[estado] ?? estado;
}

export function etiquetaOrigen(origen: string): string {
  return ETIQUETAS_ORIGEN[origen] ?? origen;
}

const FORMATO_DIA = new Intl.DateTimeFormat("es-NI", {
  dateStyle: "short",
  timeZone: "America/Managua",
});

const FORMATO_MES = new Intl.DateTimeFormat("es-NI", {
  month: "long",
  year: "numeric",
  timeZone: "America/Managua",
});

const FORMATO_MONEDA = new Intl.NumberFormat("es-NI", {
  maximumFractionDigits: 0,
});

const FORMATO_DECIMAL = new Intl.NumberFormat("es-NI", {
  maximumFractionDigits: 2,
});

export function formatearFecha(valor: string): string {
  const fecha = new Date(`${valor}T12:00:00Z`);
  if (Number.isNaN(fecha.getTime())) return valor;
  return FORMATO_DIA.format(fecha);
}

export function formatearMes(fecha: Date): string {
  return FORMATO_MES.format(fecha);
}

export function formatearCordobas(valor: number): string {
  return `C$ ${FORMATO_MONEDA.format(valor)}`;
}

export function formatearDecimal(valor: number): string {
  return FORMATO_DECIMAL.format(valor);
}

export function formatearPorcentaje(valor: number | null): string {
  if (valor === null) return "Sin datos previos";
  const signo = valor > 0 ? "+" : "";
  return `${signo}${formatearDecimal(valor)} %`;
}

export function fechaLocalISO(fecha = new Date()): string {
  const partes = new Intl.DateTimeFormat("en-CA", {
    year: "numeric",
    month: "2-digit",
    day: "2-digit",
    timeZone: "America/Managua",
  }).formatToParts(fecha);
  const porTipo = Object.fromEntries(
    partes.map((parte) => [parte.type, parte.value])
  );
  return `${porTipo.year}-${porTipo.month}-${porTipo.day}`;
}

export function primerDiaMesISO(fecha = new Date()): string {
  const partes = fechaLocalISO(fecha).split("-");
  return `${partes[0]}-${partes[1]}-01`;
}

export function nombreMes(anio: number, mes: number): string {
  return FORMATO_MES.format(new Date(Date.UTC(anio, mes - 1, 15, 12)));
}
