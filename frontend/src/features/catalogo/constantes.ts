export const TALLAS = ["S", "M", "L", "XL"] as const;

export const CATEGORIAS = [
  "niños",
  "navideña",
  "shorts",
  "camisas",
  "pantalones",
  "vestidos",
  "gorras",
  "zapatos",
] as const;

export const SEXOS = ["mujer", "hombre", "niño", "niña", "unisex"] as const;

export const DISPONIBILIDADES = [
  { valor: "todas", etiqueta: "Todas" },
  { valor: "disponible", etiqueta: "Disponible" },
  { valor: "apartada", etiqueta: "Apartada" },
] as const;

export type Disponibilidad = (typeof DISPONIBILIDADES)[number]["valor"];

export function etiquetaCategoria(categoria: string): string {
  return categoria.charAt(0).toLocaleUpperCase("es") + categoria.slice(1);
}

export function etiquetaSexo(sexo: string): string {
  return sexo.charAt(0).toLocaleUpperCase("es") + sexo.slice(1);
}
