import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { beforeEach, describe, expect, it, vi } from "vitest";

import * as adminApi from "../../lib/adminApi";
import type { VentaAdmin } from "../../lib/adminApi";
import { VentasPanel } from "./VentasPanel";

vi.mock("../../lib/adminApi", () => ({
  listarVentas: vi.fn(),
  anularVenta: vi.fn(),
}));

const VENTA: VentaAdmin = {
  id: "00000000-0000-4000-8000-000000000101",
  prenda_id: "00000000-0000-4000-8000-000000000001",
  prenda_codigo: "CVH-1001",
  prenda_nombre: "Camisa azul",
  prenda_talla: "M",
  apartado_id: null,
  cliente_nombre: null,
  monto: 450,
  monto_total: 450,
  anticipo_pendiente: false,
  fecha_hora: "2026-12-14T18:00:00Z",
  anulada: false,
  anulada_motivo: null,
};

describe("panel de ventas", () => {
  beforeEach(() => {
    vi.clearAllMocks();
    vi.mocked(adminApi.listarVentas).mockResolvedValue([VENTA]);
    vi.mocked(adminApi.anularVenta).mockResolvedValue({
      ...VENTA,
      anulada: true,
      anulada_motivo: "Devolución por talla",
    });
  });

  it("lista las ventas y anula una devolución con motivo", async () => {
    const confirmar = vi
      .spyOn(window, "prompt")
      .mockReturnValue("Devolución por talla");
    render(<VentasPanel />);

    expect(await screen.findByText("Camisa azul")).toBeInTheDocument();
    expect(screen.getAllByText("C$ 450").length).toBeGreaterThan(0);
    expect(screen.getByText("Visitante")).toBeInTheDocument();
    expect(adminApi.listarVentas).toHaveBeenCalledWith({
      desde: expect.any(String),
      hasta: expect.any(String),
      incluirAnuladas: true,
    });

    fireEvent.click(screen.getByLabelText("Incluir anuladas"));
    await waitFor(() =>
      expect(adminApi.listarVentas).toHaveBeenLastCalledWith({
        desde: expect.any(String),
        hasta: expect.any(String),
        incluirAnuladas: false,
      })
    );

    fireEvent.click(
      screen.getByRole("button", { name: "Anular devolución" })
    );

    await waitFor(() =>
      expect(adminApi.anularVenta).toHaveBeenCalledWith(
        VENTA.id,
        "Devolución por talla"
      )
    );
    expect(
      await screen.findByText(/Venta de CVH-1001 anulada/)
    ).toBeInTheDocument();
    confirmar.mockRestore();
  });

  it("muestra el saldo de un anticipo como ingreso parcial", async () => {
    vi.mocked(adminApi.listarVentas).mockResolvedValue([
      {
        ...VENTA,
        monto: 225,
        monto_total: 450,
        anticipo_pendiente: true,
      },
    ]);
    render(<VentasPanel />);

    expect(await screen.findByText("Anticipo recibido")).toBeInTheDocument();
    expect(screen.getByText("C$ 225 de C$ 450")).toBeInTheDocument();
    expect(screen.getAllByText("C$ 225").length).toBeGreaterThan(1);
    expect(
      screen.getByRole("button", { name: "Devolver anticipo" })
    ).toBeInTheDocument();
  });
});
