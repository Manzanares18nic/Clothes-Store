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
