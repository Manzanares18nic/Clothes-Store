export const API_BASE = (import.meta.env.VITE_API_BASE_URL ?? "/api").replace(
  /\/$/,
  ""
);

export class ErrorHttp extends Error {
  readonly status: number;

  constructor(status: number, mensaje: string) {
    super(mensaje);
    this.name = "ErrorHttp";
    this.status = status;
  }
}

export function mensajeDeError(error: unknown): string {
  if (error instanceof Error && error.message) return error.message;
  return "Ocurrió un error inesperado. Intentá de nuevo.";
}

async function leerMensaje(respuesta: Response): Promise<string> {
  try {
    const datos = (await respuesta.json()) as {
      detail?: string | Array<{ msg?: string }>;
    };
    if (typeof datos.detail === "string") return datos.detail;
    if (Array.isArray(datos.detail)) {
      return datos.detail
        .map((item) => item.msg ?? "")
        .filter(Boolean)
        .join(" ");
    }
  } catch {
    // La respuesta no era JSON; se usa el mensaje genérico.
  }
  return `La solicitud falló (${respuesta.status}).`;
}

export async function pedirJson<T>(
  ruta: string,
  opciones: RequestInit = {}
): Promise<T> {
  const cabeceras = new Headers(opciones.headers);
  cabeceras.set("Accept", "application/json");
  const cuerpoMultipart =
    typeof FormData !== "undefined" && opciones.body instanceof FormData;
  if (opciones.body && !cuerpoMultipart && !cabeceras.has("Content-Type")) {
    cabeceras.set("Content-Type", "application/json");
  }

  const respuesta = await fetch(`${API_BASE}${ruta}`, {
    credentials: "include",
    ...opciones,
    headers: cabeceras,
  });

  if (!respuesta.ok) {
    throw new ErrorHttp(respuesta.status, await leerMensaje(respuesta));
  }

  if (respuesta.status === 204) {
    return undefined as T;
  }

  return (await respuesta.json()) as T;
}
