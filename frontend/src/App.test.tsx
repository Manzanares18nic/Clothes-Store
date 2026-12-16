import { render, screen } from "@testing-library/react";
import { beforeEach, describe, expect, it, vi } from "vitest";

import { App } from "./App";
import * as api from "./lib/api";

vi.mock("./lib/api", () => ({
  obtenerPrendas: vi.fn(),
  obtenerCategorias: vi.fn(),
  obtenerConfiguracion: vi.fn(),
  obtenerFaq: vi.fn(),
  registrarEvento: vi.fn(),
}));

const CONFIGURACION: api.ConfiguracionPublica = {
  telefono_whatsapp: "50586352230",
  direccion: "Villa Holanda, Masaya",
  horario: { lunes: { abre: "08:00", cierra: "21:30" } },
  apartado_horas: 4,
};

describe("App", () => {
  beforeEach(() => {
    vi.clearAllMocks();
    vi.mocked(api.obtenerPrendas).mockResolvedValue([]);
    vi.mocked(api.obtenerCategorias).mockResolvedValue([]);
    vi.mocked(api.obtenerConfiguracion).mockResolvedValue(CONFIGURACION);
    vi.mocked(api.obtenerFaq).mockResolvedValue([]);
    vi.mocked(api.registrarEvento).mockResolvedValue(undefined);
  });

  it("muestra el título del negocio", async () => {
    render(<App />);

    expect(
      screen.getByRole("heading", { name: /Pulpería Ciber Villa Holanda/i })
    ).toBeInTheDocument();
    expect(
      await screen.findByText(/No encontramos prendas con esos filtros/)
    ).toBeInTheDocument();
  });
});
