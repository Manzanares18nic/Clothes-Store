import { API_BASE, pedirJson } from "./http";

export type EstadoPrenda = "disponible" | "apartada";

export interface PrendaPublica {
  id: string;
  codigo: string;
  nombre: string;
  talla: string;
  precio: number;
  categoria: string;
  sexo: string;
  estado: EstadoPrenda;
  foto_url: string | null;
}

export interface FaqPublica {
  id: string;
  pregunta: string;
  respuesta: string;
  orden: number;
}

export interface HorarioDia {
  abre: string;
  cierra: string;
}

export interface ConfiguracionPublica {
  telefono_whatsapp: string;
  direccion: string;
  horario: Record<string, HorarioDia>;
  apartado_horas: number;
}

export type OrigenEvento = "wa" | "qr" | "directo";
export type TipoEvento = "ver_prenda" | "pedir_whatsapp" | "faq_abierta";

export interface EventoPublico {
  tipo: TipoEvento;
  prenda_id?: string;
  origen?: OrigenEvento;
}

export function obtenerPrendas(): Promise<PrendaPublica[]> {
  return pedirJson<PrendaPublica[]>("/publico/prendas", {
    cache: "no-store",
  });
}

export function obtenerCategorias(): Promise<string[]> {
  return pedirJson<string[]>("/publico/categorias");
}

export function obtenerFaq(): Promise<FaqPublica[]> {
  return pedirJson<FaqPublica[]>("/publico/faq");
}

export function obtenerConfiguracion(): Promise<ConfiguracionPublica> {
  return pedirJson<ConfiguracionPublica>("/publico/configuracion");
}

export async function registrarEvento(evento: EventoPublico): Promise<void> {
  try {
    const { origen = "directo", ...datos } = evento;
    await fetch(
      `${API_BASE}/publico/eventos?src=${encodeURIComponent(origen)}`,
      {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(datos),
        keepalive: true,
      }
    );
  } catch {
    // Un evento no debe interrumpir la navegación ni el uso del catálogo.
  }
}
