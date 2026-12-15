import { describe, expect, it } from "vitest";

import type { PrendaPublica } from "./api";
import {
  construirEnlaceWhatsApp,
  construirMensajePrenda,
} from "./whatsapp";

const prenda: PrendaPublica = {
  id: "00000000-0000-4000-8000-000000000001",
  codigo: "CVH-0123",
  nombre: "Camisa azul",
  talla: "M",
  precio: 450,
  categoria: "camisas",
  sexo: "hombre",
  estado: "disponible",
  foto_url: null,
};

describe("enlaces de WhatsApp", () => {
  it("arma el mensaje con código, nombre, talla y precio", () => {
    expect(construirMensajePrenda(prenda)).toBe(
      "Hola, me interesa la prenda CVH-0123: Camisa azul (talla M, C$450). ¿Sigue disponible?"
    );
  });

  it("codifica el mensaje en el enlace de wa.me", () => {
    const enlace = construirEnlaceWhatsApp(
      "50586352230",
      construirMensajePrenda(prenda)
    );

    expect(enlace).toContain("https://wa.me/50586352230?text=");
    expect(decodeURIComponent(enlace)).toContain(
      "prenda CVH-0123: Camisa azul (talla M, C$450)"
    );
  });

  it("no agrega texto cuando el enlace es simple", () => {
    expect(construirEnlaceWhatsApp("50586352230")).toBe(
      "https://wa.me/50586352230"
    );
  });
});
