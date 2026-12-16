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
