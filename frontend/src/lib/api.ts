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
  texto_politica_devoluciones: string;
  apartado_horas: number;
}

export type OrigenEvento = "wa" | "qr" | "directo";
export type TipoEvento = "ver_prenda" | "pedir_whatsapp" | "faq_abierta";

export interface EventoPublico {
  tipo: TipoEvento;
  prenda_id?: string;
  origen?: OrigenEvento;
}

const API_BASE = (import.meta.env.VITE_API_BASE_URL ?? "/api").replace(
  /\/$/,
  ""
);

async function pedirJson<T>(ruta: string): Promise<T> {
  const respuesta = await fetch(`${API_BASE}${ruta}`, {
    headers: { Accept: "application/json" },
  });

  if (!respuesta.ok) {
    throw new Error(`No se pudo cargar la información (${respuesta.status}).`);
  }

  return (await respuesta.json()) as T;
}

export function obtenerPrendas(): Promise<PrendaPublica[]> {
  return pedirJson<PrendaPublica[]>("/publico/prendas");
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
