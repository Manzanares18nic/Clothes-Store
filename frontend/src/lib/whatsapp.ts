import type { PrendaPublica } from "./api";

export function construirMensajePrenda(prenda: PrendaPublica): string {
  return `Hola, me interesa la prenda ${prenda.codigo}: ${prenda.nombre} (talla ${prenda.talla}, C$${prenda.precio}). ¿Sigue disponible?`;
}

export function construirEnlaceWhatsApp(
  telefono: string,
  mensaje?: string
): string {
  const base = `https://wa.me/${telefono}`;
  if (!mensaje) return base;
  return `${base}?text=${encodeURIComponent(mensaje)}`;
}
