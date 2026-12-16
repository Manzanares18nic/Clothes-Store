import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { beforeEach, describe, expect, it, vi } from "vitest";

import * as adminApi from "../../lib/adminApi";
import type { PrendaAdmin } from "../../lib/adminApi";
import { PrendaNuevaForm } from "./PrendaNuevaForm";

vi.mock("../../lib/adminApi", () => ({
  crearPrenda: vi.fn(),
  editarPrenda: vi.fn(),
}));

const PRENDA: PrendaAdmin = {
  id: "00000000-0000-4000-8000-000000000301",
  codigo: "CVH-0001",
  nombre: "Camisa azul",
  talla: "M",
  precio: 450,
  categoria: "camisas",
  sexo: "hombre",
  estado: "disponible",
  foto_url: null,
  apartado: null,
};

describe("formulario de nueva prenda", () => {
  beforeEach(() => {
    vi.clearAllMocks();
    vi.mocked(adminApi.crearPrenda).mockResolvedValue(PRENDA);
  });

  it("exige una foto antes de crear una prenda", async () => {
    const alCrear = vi.fn();
    render(
      <PrendaNuevaForm
        alCrear={alCrear}
        alCancelar={vi.fn()}
        categorias={["camisas"]}
      />
    );

    expect(screen.getByLabelText(/Foto obligatoria/)).toBeRequired();
    fireEvent.click(screen.getByRole("button", { name: "Guardar prenda" }));

    await waitFor(() => {
      expect(adminApi.crearPrenda).not.toHaveBeenCalled();
      expect(alCrear).not.toHaveBeenCalled();
    });
  });
});
