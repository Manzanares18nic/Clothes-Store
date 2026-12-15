import { render, screen } from "@testing-library/react";
import { beforeEach, describe, expect, it, vi } from "vitest";

import * as adminApi from "../../lib/adminApi";
import type { DashboardVentas } from "../../lib/adminApi";
import { DashboardPanel } from "./DashboardPanel";

vi.mock("../../lib/adminApi", () => ({
  obtenerDashboard: vi.fn(),
}));

const DASHBOARD: DashboardVentas = {
  desde: "2026-12-01",
  hasta: "2026-12-31",
  vista: "dia",
  hoy: { total: 450, ventas: 1, ticket_promedio: 450 },
  semana: { total: 450, ventas: 1, ticket_promedio: 450 },
  mes: { total: 1250, ventas: 2, ticket_promedio: 625 },
  rango: { total: 1250, ventas: 2, ticket_promedio: 625 },
  comparativas: [
    {
      etiqueta: "Este mes contra el mes anterior",
      total_actual: 1250,
      total_anterior: 1000,
      ventas_actual: 2,
      ventas_anterior: 1,
      variacion_porcentaje: 25,
    },
  ],
  serie: [
    {
      etiqueta: "2026-12-14",
      desde: "2026-12-14",
      hasta: "2026-12-14",
      total: 450,
      ventas: 1,
    },
    {
      etiqueta: "2026-12-15",
      desde: "2026-12-15",
      hasta: "2026-12-15",
      total: 800,
      ventas: 1,
    },
  ],
  categorias: [{ categoria: "camisas", total: 450, ventas: 1 }],
  sexos: [{ sexo: "hombre", total: 450, ventas: 1 }],
  top_prendas: [
    {
      prenda_id: "00000000-0000-4000-8000-000000000001",
      codigo: "CVH-1001",
      nombre: "Camisa azul",
      ventas: 1,
      total: 450,
    },
  ],
  sin_venta_60_dias: [
    {
      prenda_id: "00000000-0000-4000-8000-000000000002",
      codigo: "CVH-1002",
      nombre: "Gorra vieja",
      estado: "disponible",
      precio: 150,
      ultima_venta: null,
      dias_sin_venta: null,
    },
  ],
  interes_whatsapp: 7,
  advertencia:
    "Estas cifras solo incluyen la ropa registrada en el sistema. No incluyen las ventas de la pulpería.",
};

describe("dashboard de ventas", () => {
  beforeEach(() => {
    vi.clearAllMocks();
    vi.mocked(adminApi.obtenerDashboard).mockResolvedValue(DASHBOARD);
  });

  it("muestra totales, advertencia y métricas del rango", async () => {
    render(<DashboardPanel />);

    expect(
      await screen.findByText(/No incluyen las ventas de la pulpería/)
    ).toBeInTheDocument();
    expect(screen.getAllByText("C$ 1,250").length).toBeGreaterThan(0);
    expect(screen.getByText("C$ 625")).toBeInTheDocument();
    expect(screen.getByText("+25 %")).toBeInTheDocument();
    expect(screen.getByText("Camisas")).toBeInTheDocument();
    expect(screen.getByText("Hombre")).toBeInTheDocument();
    expect(screen.getByText("CVH-1001")).toBeInTheDocument();
    expect(screen.getByText("Gorra vieja")).toBeInTheDocument();
    expect(screen.getByText("Nunca vendida")).toBeInTheDocument();
    expect(
      screen.getByRole("img", { name: "Gráfica de ventas" })
    ).toBeInTheDocument();
  });
});
