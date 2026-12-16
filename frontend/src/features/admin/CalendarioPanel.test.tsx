import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { beforeEach, describe, expect, it, vi } from "vitest";

import * as adminApi from "../../lib/adminApi";
import type { CalendarioMes, VentaAdmin } from "../../lib/adminApi";
import {
  fechaLocalISO,
  formatearCordobas,
  formatearFecha,
  nombreMes,
} from "../../lib/fechas";
import { CalendarioPanel } from "./CalendarioPanel";

vi.mock("../../lib/adminApi", () => ({
  obtenerCalendario: vi.fn(),
  listarVentas: vi.fn(),
}));

const VENTA: VentaAdmin = {
  id: "00000000-0000-4000-8000-000000000101",
  prenda_id: "00000000-0000-4000-8000-000000000001",
  prenda_codigo: "CVH-1001",
  prenda_nombre: "Camisa azul",
  prenda_talla: "M",
  apartado_id: null,
  cliente_nombre: null,
  monto: 500,
  monto_total: 500,
  anticipo_pendiente: false,
  fecha_hora: "2026-01-05T18:00:00Z",
  anulada: false,
  anulada_motivo: null,
};

function calendarioDeMes(anio: number, mes: number): CalendarioMes {
  const totalDias = new Date(Date.UTC(anio, mes, 0)).getUTCDate();
  const dias = Array.from({ length: totalDias }, (_, indice) => {
    const dia = indice + 1;
    return {
      fecha: `${anio}-${String(mes).padStart(2, "0")}-${String(dia).padStart(
        2,
        "0"
      )}`,
      total: dia === 5 ? 500 : 0,
      ventas: dia === 5 ? 1 : 0,
    };
  });
  return { anio, mes, total: 500, ventas: 1, dias };
}

describe("calendario de ventas", () => {
  const hoy = fechaLocalISO();
  const anio = Number(hoy.slice(0, 4));
  const mes = Number(hoy.slice(5, 7));
  const fechaVenta = `${anio}-${String(mes).padStart(2, "0")}-05`;

  beforeEach(() => {
    vi.clearAllMocks();
    vi.mocked(adminApi.obtenerCalendario).mockImplementation(
      async (anioApi, mesApi) => calendarioDeMes(anioApi, mesApi)
    );
    vi.mocked(adminApi.listarVentas).mockResolvedValue([VENTA]);
  });

  it("muestra el mes y el detalle al tocar un día", async () => {
    render(<CalendarioPanel />);

    expect(
      await screen.findByText(nombreMes(anio, mes))
    ).toBeInTheDocument();
    const etiquetaDia = `${formatearFecha(fechaVenta)}: ${formatearCordobas(
      500
    )}`;
    fireEvent.click(screen.getByRole("button", { name: etiquetaDia }));

    await waitFor(() =>
      expect(adminApi.listarVentas).toHaveBeenCalledWith({
        desde: fechaVenta,
        hasta: fechaVenta,
        incluirAnuladas: true,
      })
    );
    expect(
      await screen.findByText(`Detalle del ${formatearFecha(fechaVenta)}`)
    ).toBeInTheDocument();
    expect(await screen.findByText(/Camisa azul/)).toBeInTheDocument();
  });
});
