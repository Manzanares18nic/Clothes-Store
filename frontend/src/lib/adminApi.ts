import { pedirJson } from "./http";

export interface SesionAdmin {
  correo: string;
}

export interface MensajeApi {
  mensaje: string;
}

export interface ApartadoActivoResumen {
  id: string;
  nombre_cliente: string;
  telefono: string;
  estado: string;
  vence_en: string;
  extensiones: number;
  anticipo_recibido: boolean;
}

export interface PrendaAdmin {
  id: string;
  codigo: string;
  nombre: string;
  talla: string;
  precio: number;
  categoria: string;
  sexo: string;
  estado: string;
  foto_url: string | null;
  apartado: ApartadoActivoResumen | null;
}

export interface NuevaPrenda {
  nombre: string;
  talla: string;
  precio: number;
  categoria: string;
  sexo: string;
  foto: File;
}

export interface ClienteLista {
  id: string;
  telefono: string;
  nombre_ultimo: string;
  requiere_anticipo: boolean;
}

export interface NuevoCliente {
  telefono: string;
  nombre: string;
}

export type OrigenApartado = "wa" | "qr" | "directo" | "desconocido";

export interface ApartadoAdmin {
  id: string;
  prenda_id: string;
  prenda_codigo: string;
  prenda_nombre: string;
  cliente_id: string;
  telefono: string;
  nombre_cliente: string;
  estado: string;
  inicio: string;
  vence_en: string;
  extensiones: number;
  anticipo_recibido: boolean;
  origen: string;
  creado_en: string;
  cerrado_en: string | null;
}

export interface NuevoApartado {
  prenda_id: string;
  telefono: string;
  nombre: string;
  origen: OrigenApartado;
  anticipo_recibido: boolean;
}

export interface ApartadoHistorial {
  id: string;
  prenda_codigo: string;
  prenda_nombre: string;
  estado: string;
  inicio: string;
  vence_en: string;
  anticipo_recibido: boolean;
  creado_en: string;
}

export interface ClienteHistorial {
  id: string;
  telefono: string;
  nombre_ultimo: string;
  requiere_anticipo: boolean;
  notas: string | null;
  creado_en: string;
  total_apartados: number;
  recogidos: number;
  vencidos: number;
  no_llegaron: number;
  alerta: string | null;
  apartados: ApartadoHistorial[];
}

export interface CambiosCliente {
  requiere_anticipo?: boolean;
  notas?: string | null;
}

export function iniciarSesion(
  correo: string,
  password: string
): Promise<SesionAdmin> {
  return pedirJson<SesionAdmin>("/auth/login", {
    method: "POST",
    body: JSON.stringify({ correo, password }),
  });
}

export function obtenerSesion(): Promise<SesionAdmin> {
  return pedirJson<SesionAdmin>("/auth/sesion");
}

export function cerrarSesion(): Promise<MensajeApi> {
  return pedirJson<MensajeApi>("/auth/logout", { method: "POST" });
}

export function solicitarRecuperacion(correo: string): Promise<MensajeApi> {
  return pedirJson<MensajeApi>("/auth/recuperar", {
    method: "POST",
    body: JSON.stringify({ correo }),
  });
}

export function restablecerPassword(
  token: string,
  password: string
): Promise<MensajeApi> {
  return pedirJson<MensajeApi>("/auth/restablecer", {
    method: "POST",
    body: JSON.stringify({ token, password }),
  });
}

export function buscarPrendas(q = ""): Promise<PrendaAdmin[]> {
  const consulta = q.trim() ? `?q=${encodeURIComponent(q.trim())}` : "";
  return pedirJson<PrendaAdmin[]>(`/admin/prendas${consulta}`);
}

export function crearPrenda(datos: NuevaPrenda): Promise<PrendaAdmin> {
  const formulario = new FormData();
  formulario.set("nombre", datos.nombre);
  formulario.set("talla", datos.talla);
  formulario.set("precio", String(datos.precio));
  formulario.set("categoria", datos.categoria);
  formulario.set("sexo", datos.sexo);
  formulario.set("foto", datos.foto);

  return pedirJson<PrendaAdmin>("/admin/prendas", {
    method: "POST",
    body: formulario,
  });
}

export function editarPrenda(
  id: string,
  datos: Omit<NuevaPrenda, "foto"> & {
    foto?: File;
    quitar_foto: boolean;
  }
): Promise<PrendaAdmin> {
  const formulario = new FormData();
  formulario.set("nombre", datos.nombre);
  formulario.set("talla", datos.talla);
  formulario.set("precio", String(datos.precio));
  formulario.set("categoria", datos.categoria);
  formulario.set("sexo", datos.sexo);
  formulario.set("quitar_foto", String(datos.quitar_foto));
  if (datos.foto) formulario.set("foto", datos.foto);
  return pedirJson<PrendaAdmin>(`/admin/prendas/${id}`, {
    method: "PUT",
    body: formulario,
  });
}

export function eliminarPrenda(id: string): Promise<void> {
  return pedirJson<void>(`/admin/prendas/${id}`, { method: "DELETE" });
}

export function listarCategorias(): Promise<string[]> {
  return pedirJson<{ nombre: string }[]>("/admin/categorias").then((datos) =>
    datos.map((categoria) => categoria.nombre)
  );
}

export function crearCategoria(nombre: string): Promise<{ nombre: string }> {
  return pedirJson<{ nombre: string }>("/admin/categorias", {
    method: "POST",
    body: JSON.stringify({ nombre }),
  });
}

export function eliminarCategoria(nombre: string): Promise<void> {
  return pedirJson<void>(`/admin/categorias/${encodeURIComponent(nombre)}`, {
    method: "DELETE",
  });
}

export function listarApartados(): Promise<ApartadoAdmin[]> {
  return pedirJson<ApartadoAdmin[]>("/admin/apartados");
}

export function crearApartado(datos: NuevoApartado): Promise<ApartadoAdmin> {
  return pedirJson<ApartadoAdmin>("/admin/apartados", {
    method: "POST",
    body: JSON.stringify(datos),
  });
}

export function extenderApartado(id: string): Promise<ApartadoAdmin> {
  return pedirJson<ApartadoAdmin>(`/admin/apartados/${id}/extender`, {
    method: "POST",
  });
}

export function marcarAnticipo(id: string): Promise<ApartadoAdmin> {
  return pedirJson<ApartadoAdmin>(`/admin/apartados/${id}/anticipo`, {
    method: "POST",
  });
}

export function cerrarApartado(
  id: string,
  estado: "cancelada" | "no_llego"
): Promise<ApartadoAdmin> {
  return pedirJson<ApartadoAdmin>(`/admin/apartados/${id}/cerrar`, {
    method: "POST",
    body: JSON.stringify({ estado }),
  });
}

export function buscarCliente(telefono: string): Promise<ClienteHistorial> {
  return pedirJson<ClienteHistorial>(
    `/admin/clientes/${encodeURIComponent(telefono.trim())}`
  );
}

export function listarClientes(q = ""): Promise<ClienteLista[]> {
  const consulta = q.trim() ? `?q=${encodeURIComponent(q.trim())}` : "";
  return pedirJson<ClienteLista[]>(`/admin/clientes${consulta}`);
}

export function crearCliente(datos: NuevoCliente): Promise<ClienteLista> {
  return pedirJson<ClienteLista>("/admin/clientes", {
    method: "POST",
    body: JSON.stringify(datos),
  });
}

export function actualizarCliente(
  id: string,
  cambios: CambiosCliente
): Promise<ClienteHistorial> {
  return pedirJson<ClienteHistorial>(`/admin/clientes/${id}`, {
    method: "PATCH",
    body: JSON.stringify(cambios),
  });
}

export function borrarCliente(id: string): Promise<void> {
  return pedirJson<void>(`/admin/clientes/${id}`, { method: "DELETE" });
}

export interface VentaAdmin {
  id: string;
  prenda_id: string;
  prenda_codigo: string;
  prenda_nombre: string;
  prenda_talla: string;
  apartado_id: string | null;
  cliente_nombre: string | null;
  monto: number;
  monto_total: number;
  anticipo_pendiente: boolean;
  fecha_hora: string;
  anulada: boolean;
  anulada_motivo: string | null;
}

export interface NuevaVenta {
  prenda_id: string;
  apartado_id?: string | null;
}

export interface TotalesPeriodo {
  total: number;
  ventas: number;
}

export interface PuntoSerie {
  etiqueta: string;
  desde: string;
  hasta: string;
  total: number;
  ventas: number;
}

export interface ComparativaPeriodo {
  etiqueta: string;
  total_actual: number;
  total_anterior: number;
  ventas_actual: number;
  ventas_anterior: number;
  variacion_porcentaje: number | null;
}

export interface TotalCategoria {
  categoria: string;
  total: number;
  ventas: number;
}

export interface TotalSexo {
  sexo: string;
  total: number;
  ventas: number;
}

export interface PrendaSinVenta {
  prenda_id: string;
  codigo: string;
  nombre: string;
  estado: string;
  precio: number;
  ultima_venta: string | null;
  dias_sin_venta: number | null;
}

export type VistaDashboard = "dia" | "semana" | "mes";

export interface DashboardVentas {
  desde: string;
  hasta: string;
  vista: VistaDashboard;
  hoy: TotalesPeriodo;
  semana: TotalesPeriodo;
  mes: TotalesPeriodo;
  comparativas: ComparativaPeriodo[];
  serie: PuntoSerie[];
  categorias: TotalCategoria[];
  sexos: TotalSexo[];
  sin_venta_60_dias: PrendaSinVenta[];
  interes_whatsapp: number;
  advertencia: string;
}

export interface DiaCalendario {
  fecha: string;
  total: number;
  ventas: number;
}

export interface CalendarioMes {
  anio: number;
  mes: number;
  total: number;
  ventas: number;
  dias: DiaCalendario[];
}

export interface DiaHorario {
  abre: string;
  cierra: string;
}

export interface ConfiguracionAdmin {
  apartado_horas: number;
  horario: Record<string, DiaHorario>;
  anticipo_requerido_general: boolean;
  texto_politica_devoluciones: string;
  telefono_whatsapp: string;
  direccion: string;
}

export interface HistorialConfiguracion {
  id: string;
  clave: string;
  valor_anterior: unknown;
  valor_nuevo: unknown;
  cambiado_en: string;
}

export interface FaqAdmin {
  id: string;
  pregunta: string;
  respuesta: string;
  orden: number;
  activa: boolean;
}

export interface NuevaFaq {
  pregunta: string;
  respuesta: string;
  orden?: number;
  activa: boolean;
}

export interface CambiosFaq {
  pregunta?: string;
  respuesta?: string;
  orden?: number;
  activa?: boolean;
}

export interface FiltroVentas {
  desde?: string;
  hasta?: string;
  incluirAnuladas?: boolean;
}

function consultaVentas(filtro: FiltroVentas): string {
  const parametros = new URLSearchParams();
  if (filtro.desde) parametros.set("desde", filtro.desde);
  if (filtro.hasta) parametros.set("hasta", filtro.hasta);
  if (filtro.incluirAnuladas === false) {
    parametros.set("incluir_anuladas", "false");
  }
  const texto = parametros.toString();
  return texto ? `?${texto}` : "";
}

export function listarVentas(filtro: FiltroVentas = {}): Promise<VentaAdmin[]> {
  return pedirJson<VentaAdmin[]>(`/admin/ventas${consultaVentas(filtro)}`);
}

export function registrarVenta(datos: NuevaVenta): Promise<VentaAdmin> {
  return pedirJson<VentaAdmin>("/admin/ventas", {
    method: "POST",
    body: JSON.stringify(datos),
  });
}

export function anularVenta(
  id: string,
  motivo: string
): Promise<VentaAdmin> {
  return pedirJson<VentaAdmin>(`/admin/ventas/${id}/anular`, {
    method: "POST",
    body: JSON.stringify({ motivo }),
  });
}

export interface FiltroDashboard {
  desde?: string;
  hasta?: string;
  vista?: VistaDashboard;
}

export function obtenerDashboard(
  filtro: FiltroDashboard = {}
): Promise<DashboardVentas> {
  const parametros = new URLSearchParams();
  if (filtro.desde) parametros.set("desde", filtro.desde);
  if (filtro.hasta) parametros.set("hasta", filtro.hasta);
  if (filtro.vista) parametros.set("vista", filtro.vista);
  const texto = parametros.toString();
  return pedirJson<DashboardVentas>(
    `/admin/dashboard${texto ? `?${texto}` : ""}`
  );
}

export function obtenerCalendario(
  anio: number,
  mes: number
): Promise<CalendarioMes> {
  return pedirJson<CalendarioMes>(
    `/admin/dashboard/calendario?anio=${anio}&mes=${mes}`
  );
}

export function obtenerConfiguracion(): Promise<ConfiguracionAdmin> {
  return pedirJson<ConfiguracionAdmin>("/admin/configuracion");
}

export function guardarConfiguracion(
  datos: ConfiguracionAdmin
): Promise<ConfiguracionAdmin> {
  return pedirJson<ConfiguracionAdmin>("/admin/configuracion", {
    method: "PUT",
    body: JSON.stringify(datos),
  });
}

export function obtenerHistorialConfiguracion(): Promise<
  HistorialConfiguracion[]
> {
  return pedirJson<HistorialConfiguracion[]>(
    "/admin/configuracion/historial"
  );
}

export function listarFaqs(): Promise<FaqAdmin[]> {
  return pedirJson<FaqAdmin[]>("/admin/faq");
}

export function crearFaq(datos: NuevaFaq): Promise<FaqAdmin> {
  return pedirJson<FaqAdmin>("/admin/faq", {
    method: "POST",
    body: JSON.stringify(datos),
  });
}

export function actualizarFaq(
  id: string,
  cambios: CambiosFaq
): Promise<FaqAdmin> {
  return pedirJson<FaqAdmin>(`/admin/faq/${id}`, {
    method: "PATCH",
    body: JSON.stringify(cambios),
  });
}

export function borrarFaq(id: string): Promise<void> {
  return pedirJson<void>(`/admin/faq/${id}`, { method: "DELETE" });
}
