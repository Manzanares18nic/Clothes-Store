import { fireEvent, render, screen } from "@testing-library/react";
import { MemoryRouter, Route, Routes } from "react-router-dom";
import { beforeEach, describe, expect, it, vi } from "vitest";

import * as adminApi from "../../lib/adminApi";
import { ErrorHttp } from "../../lib/http";
import { AdminLoginPage } from "./AuthPages";

vi.mock("../../lib/adminApi", () => ({
  obtenerSesion: vi.fn(),
  iniciarSesion: vi.fn(),
  solicitarRecuperacion: vi.fn(),
  restablecerPassword: vi.fn(),
}));

function renderizarLogin() {
  return render(
    <MemoryRouter initialEntries={["/admin/login"]}>
      <Routes>
        <Route path="/admin/login" element={<AdminLoginPage />} />
        <Route path="/admin" element={<p>Panel listo</p>} />
      </Routes>
    </MemoryRouter>
  );
}

describe("login administrativo", () => {
  beforeEach(() => {
    vi.clearAllMocks();
    vi.mocked(adminApi.obtenerSesion).mockRejectedValue(
      new ErrorHttp(401, "Sesión no válida o vencida.")
    );
  });

  it("entra al panel con correo y contraseña", async () => {
    vi.mocked(adminApi.iniciarSesion).mockResolvedValue({
      correo: "admin@example.com",
    });
    renderizarLogin();

    fireEvent.change(screen.getByLabelText("Correo"), {
      target: { value: "admin@example.com" },
    });
    fireEvent.change(screen.getByLabelText("Contraseña"), {
      target: { value: "clave-segura-123" },
    });
    fireEvent.click(screen.getByRole("button", { name: "Entrar" }));

    expect(await screen.findByText("Panel listo")).toBeInTheDocument();
    expect(adminApi.iniciarSesion).toHaveBeenCalledWith(
      "admin@example.com",
      "clave-segura-123"
    );
  });

  it("muestra el error cuando las credenciales son incorrectas", async () => {
    vi.mocked(adminApi.iniciarSesion).mockRejectedValue(
      new ErrorHttp(401, "Correo o contraseña incorrectos.")
    );
    renderizarLogin();

    fireEvent.change(screen.getByLabelText("Correo"), {
      target: { value: "admin@example.com" },
    });
    fireEvent.change(screen.getByLabelText("Contraseña"), {
      target: { value: "incorrecta" },
    });
    fireEvent.click(screen.getByRole("button", { name: "Entrar" }));

    expect(await screen.findByRole("alert")).toHaveTextContent(
      "Correo o contraseña incorrectos."
    );
  });
});
