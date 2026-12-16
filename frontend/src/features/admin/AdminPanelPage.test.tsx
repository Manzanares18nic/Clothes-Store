import {
  fireEvent,
  render,
  screen,
  waitFor,
  within,
} from "@testing-library/react";
import { MemoryRouter, Route, Routes } from "react-router-dom";
import { beforeEach, describe, expect, it, vi } from "vitest";

import * as adminApi from "../../lib/adminApi";
import type {
  ApartadoAdmin,
  ClienteHistorial,
  PrendaAdmin,
  VentaAdmin,
} from "../../lib/adminApi";
import { ErrorHttp } from "../../lib/http";
import { AdminPanelPage } from "./AdminPanelPage";

vi.mock("../../lib/adminApi", () => ({
  obtenerSesion: vi.fn(),
  cerrarSesion: vi.fn(),
  buscarPrendas: vi.fn(),
  listarApartados: vi.fn(),
  listarCategorias: vi.fn(),
  listarClientes: vi.fn(),
  crearCategoria: vi.fn(),
  crearCliente: vi.fn(),
  eliminarCategoria: vi.fn(),
  eliminarPrenda: vi.fn(),
  editarPrenda: vi.fn(),
  crearApartado: vi.fn(),
  marcarAnticipo: vi.fn(),
  cerrarApartado: vi.fn(),
  buscarCliente: vi.fn(),
  actualizarCliente: vi.fn(),
  borrarCliente: vi.fn(),
  registrarVenta: vi.fn(),
  crearPrenda: vi.fn(),
}));

const PRENDAS: PrendaAdmin[] = [
  {
    id: "00000000-0000-4000-8000-000000000001",
    codigo: "CVH-1001",
    nombre: "Camisa azul",
    talla: "M",
    precio: 450,
    categoria: "camisas",
    sexo: "hombre",
    estado: "disponible",
    foto_url: null,
    apartado: null,
  },
  {
    id: "00000000-0000-4000-8000-000000000002",
    codigo: "CVH-1002",
    nombre: "Bebé navideño",
    talla: "S",
    precio: 300,
    categoria: "niños",
    sexo: "unisex",
    estado: "apartada",
    foto_url: null,
    apartado: {
      id: "00000000-0000-4000-8000-000000000020",
      nombre_cliente: "Ana Pérez",
      telefono: "88880001",
      estado: "confirmada",
      vence_en: "2026-12-14T22:00:00Z",
      extensiones: 0,
      anticipo_recibido: false,
    },
  },
];

const APARTADO: ApartadoAdmin = {
  id: "00000000-0000-4000-8000-000000000030",
  prenda_id: PRENDAS[0].id,
  prenda_codigo: "CVH-1001",
  prenda_nombre: "Camisa azul",
  cliente_id: "00000000-0000-4000-8000-000000000040",
  telefono: "86352230",
  nombre_cliente: "Juana Pérez",
  estado: "confirmada",
  inicio: "2026-12-14T18:00:00Z",
  vence_en: "2026-12-14T22:00:00Z",
  extensiones: 0,
  anticipo_recibido: false,
  origen: "wa",
  creado_en: "2026-12-14T18:00:00Z",
  cerrado_en: null,
};

const VENTA: VentaAdmin = {
  id: "00000000-0000-4000-8000-000000000060",
  prenda_id: PRENDAS[0].id,
  prenda_codigo: "CVH-1001",
  prenda_nombre: "Camisa azul",
  prenda_talla: "M",
  apartado_id: null,
  cliente_nombre: null,
  monto: 450,
  monto_total: 450,
  anticipo_pendiente: false,
  fecha_hora: "2026-12-14T20:00:00Z",
  anulada: false,
  anulada_motivo: null,
};

const CLIENTE: ClienteHistorial = {
  id: "00000000-0000-4000-8000-000000000040",
  telefono: "88880008",
  nombre_ultimo: "Cliente Vencido",
  requiere_anticipo: false,
  notas: null,
  creado_en: "2026-01-01T12:00:00Z",
  total_apartados: 3,
  recogidos: 1,
  vencidos: 1,
  no_llegaron: 1,
  alerta:
    "Esta persona tuvo 2 apartados vencidos. Considerar anticipo.",
  apartados: [
    {
      id: "00000000-0000-4000-8000-000000000050",
      prenda_codigo: "CVH-1001",
      prenda_nombre: "Camisa azul",
      estado: "vencida",
      inicio: "2026-11-01T12:00:00Z",
      vence_en: "2026-11-01T16:00:00Z",
      anticipo_recibido: false,
      creado_en: "2026-11-01T12:00:00Z",
    },
  ],
};

function renderizarPanel() {
  return render(
    <MemoryRouter initialEntries={["/admin"]}>
      <AdminPanelPage />
    </MemoryRouter>
  );
}

describe("panel administrativo", () => {
  beforeEach(() => {
    vi.clearAllMocks();
    vi.mocked(adminApi.obtenerSesion).mockResolvedValue({
      correo: "admin@example.com",
    });
    vi.mocked(adminApi.buscarPrendas).mockResolvedValue(PRENDAS);
    vi.mocked(adminApi.listarApartados).mockResolvedValue([]);
    vi.mocked(adminApi.listarCategorias).mockResolvedValue([
      "camisas",
      "niños",
    ]);
    vi.mocked(adminApi.listarClientes).mockResolvedValue([]);
    vi.mocked(adminApi.crearApartado).mockResolvedValue(APARTADO);
    vi.mocked(adminApi.buscarCliente).mockResolvedValue(CLIENTE);
    vi.mocked(adminApi.cerrarSesion).mockResolvedValue({
      mensaje: "Sesión cerrada.",
    });
    vi.mocked(adminApi.registrarVenta).mockResolvedValue(VENTA);
  });

  it("busca prendas por código y por nombre sin distinguir tildes", async () => {
    renderizarPanel();

    expect(await screen.findByText("Camisa azul")).toBeInTheDocument();
    expect(screen.getByText("Bebé navideño")).toBeInTheDocument();

    fireEvent.change(screen.getByLabelText("Buscar por código o nombre"), {
      target: { value: "1002" },
    });

    expect(screen.getByText("Bebé navideño")).toBeInTheDocument();
    expect(screen.queryByText("Camisa azul")).not.toBeInTheDocument();

    fireEvent.change(screen.getByLabelText("Buscar por código o nombre"), {
      target: { value: "BEBE" },
    });
    expect(screen.getByText("Bebé navideño")).toBeInTheDocument();
  });

  it("ordena prendas por disponibilidad y filtra cada estado", async () => {
    vi.mocked(adminApi.buscarPrendas).mockResolvedValue([
      { ...PRENDAS[1] },
      {
        ...PRENDAS[0],
        id: "00000000-0000-4000-8000-000000000003",
        codigo: "CVH-1003",
        nombre: "Prenda vendida",
        estado: "vendida",
      },
      { ...PRENDAS[0] },
    ]);
    renderizarPanel();

    await screen.findByText("Camisa azul");
    const nombresIniciales = screen
      .getAllByRole("heading", { level: 3 })
      .map((heading) => heading.textContent);
    expect(nombresIniciales).toEqual([
      "Camisa azul",
      "Bebé navideño",
      "Prenda vendida",
    ]);

    fireEvent.change(screen.getByLabelText("Filtrar por estado"), {
      target: { value: "vendida" },
    });
    expect(screen.getByText("Prenda vendida")).toBeInTheDocument();
    expect(screen.queryByText("Camisa azul")).not.toBeInTheDocument();
    expect(screen.queryByText("Bebé navideño")).not.toBeInTheDocument();

    fireEvent.change(screen.getByLabelText("Filtrar por estado"), {
      target: { value: "apartada" },
    });
    expect(screen.getByText("Bebé navideño")).toBeInTheDocument();
    expect(screen.queryByText("Prenda vendida")).not.toBeInTheDocument();
  });

  it("abre el formulario para agregar ropa desde la sección Prendas", async () => {
    renderizarPanel();

    fireEvent.click(await screen.findByRole("button", { name: "Agregar prenda" }));

    expect(
      screen.getByRole("heading", { name: "Agregar prenda al catálogo" })
    ).toBeInTheDocument();
    expect(screen.getByLabelText("Nombre")).toBeInTheDocument();
    expect(screen.getByText("Foto obligatoria")).toBeInTheDocument();
  });

  it("mantiene la gestión de categorías plegada", async () => {
    renderizarPanel();

    await screen.findByText("Camisa azul");
    const resumen = screen.getByText("Gestionar categorías");

    expect(resumen.closest("details")).not.toHaveAttribute("open");
  });

  it("abre la edición de una prenda en un diálogo", async () => {
    Object.defineProperty(HTMLDialogElement.prototype, "showModal", {
      configurable: true,
      value(this: HTMLDialogElement) {
        this.setAttribute("open", "");
      },
    });
    Object.defineProperty(HTMLDialogElement.prototype, "close", {
      configurable: true,
      value(this: HTMLDialogElement) {
        this.removeAttribute("open");
      },
    });
    renderizarPanel();

    await screen.findByText("Camisa azul");
    fireEvent.click(screen.getAllByRole("button", { name: "Editar" })[0]);

    expect(await screen.findByRole("dialog")).toBeInTheDocument();
    expect(screen.getByLabelText("Nombre")).toHaveValue("Camisa azul");
  });

  it("desactiva la edición para prendas vendidas", async () => {
    vi.mocked(adminApi.buscarPrendas).mockResolvedValue([
      ...PRENDAS,
      {
        ...PRENDAS[0],
        id: "00000000-0000-4000-8000-000000000003",
        codigo: "CVH-1003",
        nombre: "Pantalón vendido",
        estado: "vendida",
      },
    ]);
    renderizarPanel();

    await screen.findByText("Camisa azul");
    const card = screen.getByText("Pantalón vendido").closest("li");
    if (!card) throw new Error("No se encontró la tarjeta de la prenda.");
    const botonEditar = within(card).getByRole("button", { name: "Editar" });

    expect(botonEditar).toBeDisabled();
    expect(botonEditar).toHaveAttribute(
      "title",
      "No se puede editar una prenda vendida."
    );
  });

  it("crea un apartado desde la prenda seleccionada", async () => {
    Object.defineProperty(HTMLDialogElement.prototype, "showModal", {
      configurable: true,
      value(this: HTMLDialogElement) {
        this.setAttribute("open", "");
      },
    });
    Object.defineProperty(HTMLDialogElement.prototype, "close", {
      configurable: true,
      value(this: HTMLDialogElement) {
        this.removeAttribute("open");
      },
    });
    renderizarPanel();

    await screen.findByText("Camisa azul");
    fireEvent.click(screen.getAllByRole("button", { name: "Apartar" })[0]);

    expect(await screen.findByRole("dialog")).toBeInTheDocument();
    expect(
      screen.getByText("Nuevo apartado para CVH-1001")
    ).toBeInTheDocument();

    fireEvent.change(screen.getByLabelText("Nombre del cliente"), {
      target: { value: "Juana 2Pérez" },
    });
    fireEvent.change(screen.getByLabelText("Teléfono (8 dígitos)"), {
      target: { value: "8635 2230" },
    });
    fireEvent.click(screen.getByRole("button", { name: "Crear apartado" }));

    await waitFor(() =>
      expect(adminApi.crearApartado).toHaveBeenCalledWith({
        prenda_id: PRENDAS[0].id,
        nombre: "Juana Pérez",
        telefono: "86352230",
        origen: "wa",
        anticipo_recibido: false,
      })
    );
    expect(
      await screen.findByText(/Apartado creado para Juana Pérez/)
    ).toBeInTheDocument();
    fireEvent.click(screen.getByRole("button", { name: "Cerrar mensaje" }));
    expect(
      screen.queryByText(/Apartado creado para Juana Pérez/)
    ).not.toBeInTheDocument();
  });

  it("busca apartados por nombre o teléfono del cliente", async () => {
    vi.mocked(adminApi.listarApartados).mockResolvedValue([APARTADO]);
    renderizarPanel();

    await screen.findByText("Camisa azul");
    fireEvent.click(screen.getByRole("button", { name: "Apartados" }));
    expect(await screen.findByText("Juana Pérez")).toBeInTheDocument();

    fireEvent.change(
      screen.getByLabelText("Buscar por cliente, teléfono o prenda"),
      { target: { value: "8635" } }
    );
    expect(screen.getByText("Juana Pérez")).toBeInTheDocument();

    fireEvent.change(
      screen.getByLabelText("Buscar por cliente, teléfono o prenda"),
      { target: { value: "99999999" } }
    );
    expect(
      screen.getByText("No encontramos apartados para esa búsqueda.")
    ).toBeInTheDocument();
  });

  it("selecciona clientes existentes al escribir en el formulario de apartado", async () => {
    vi.mocked(adminApi.listarClientes).mockResolvedValue([
      {
        id: CLIENTE.id,
        telefono: "88880008",
        nombre_ultimo: "Cliente Vencido",
        requiere_anticipo: false,
      },
    ]);
    renderizarPanel();

    await screen.findByText("Camisa azul");
    fireEvent.click(screen.getAllByRole("button", { name: "Apartar" })[0]);
    fireEvent.change(screen.getByLabelText("Nombre del cliente"), {
      target: { value: "Cliente" },
    });

    fireEvent.click(
      await screen.findByRole("button", {
        name: "Cliente Vencido 88880008",
      })
    );

    expect(screen.getByLabelText("Nombre del cliente")).toHaveValue(
      "Cliente Vencido"
    );
    expect(screen.getByLabelText("Teléfono (8 dígitos)")).toHaveValue(
      "88880008"
    );
  });

  it("permite registrar clientes que llegan al local", async () => {
    vi.mocked(adminApi.crearCliente).mockResolvedValue({
      id: CLIENTE.id,
      telefono: "88880008",
      nombre_ultimo: "María Pérez",
      requiere_anticipo: false,
    });
    renderizarPanel();

    await screen.findByText("Camisa azul");
    fireEvent.click(screen.getByRole("button", { name: "Clientes" }));
    fireEvent.click(screen.getByRole("button", { name: "Agregar cliente" }));
    fireEvent.change(screen.getByLabelText("Nombre"), {
      target: { value: "María Pérez" },
    });
    fireEvent.change(screen.getByLabelText("Teléfono (8 dígitos)"), {
      target: { value: "88880008" },
    });
    fireEvent.click(screen.getByRole("button", { name: "Guardar cliente" }));

    await waitFor(() =>
      expect(adminApi.crearCliente).toHaveBeenCalledWith({
        nombre: "María Pérez",
        telefono: "88880008",
      })
    );
    expect(await screen.findByText("Cliente María Pérez registrado.")).toBeInTheDocument();
  });

  it("registra una venta desde una prenda disponible", async () => {
    const confirmar = vi.spyOn(window, "confirm").mockReturnValue(true);
    renderizarPanel();

    await screen.findByText("Camisa azul");
    fireEvent.click(screen.getByRole("button", { name: "Vender" }));

    await waitFor(() =>
      expect(adminApi.registrarVenta).toHaveBeenCalledWith({
        prenda_id: PRENDAS[0].id,
        apartado_id: null,
      })
    );
    expect(
      await screen.findByText(/Venta registrada para CVH-1001/)
    ).toBeInTheDocument();
    confirmar.mockRestore();
  });

  it("muestra la alerta de anticipo en el historial del cliente", async () => {
    vi.mocked(adminApi.listarClientes).mockResolvedValue([
      {
        id: CLIENTE.id,
        telefono: CLIENTE.telefono,
        nombre_ultimo: CLIENTE.nombre_ultimo,
        requiere_anticipo: CLIENTE.requiere_anticipo,
      },
    ]);
    renderizarPanel();

    await screen.findByText("Camisa azul");
    fireEvent.click(screen.getByRole("button", { name: "Clientes" }));
    fireEvent.change(screen.getByLabelText("Buscar por nombre o teléfono"), {
      target: { value: "88880008" },
    });
    fireEvent.click(screen.getByRole("button", { name: "Buscar" }));
    fireEvent.click(await screen.findByRole("button", { name: "Ver ficha" }));

    expect(
      await screen.findByText(
        "Esta persona tuvo 2 apartados vencidos. Considerar anticipo."
      )
    ).toBeInTheDocument();
    expect(screen.getAllByText("Cliente Vencido").length).toBeGreaterThan(0);
    expect(adminApi.buscarCliente).toHaveBeenCalledWith("88880008");

    fireEvent.click(
      screen.getByRole("button", { name: "Cerrar ficha del cliente" })
    );
    expect(
      screen.queryByText(
        "Esta persona tuvo 2 apartados vencidos. Considerar anticipo."
      )
    ).not.toBeInTheDocument();
  });

  it("redirige al login cuando no hay sesión", async () => {
    vi.mocked(adminApi.obtenerSesion).mockRejectedValueOnce(
      new ErrorHttp(401, "Sesión no válida o vencida.")
    );

    render(
      <MemoryRouter initialEntries={["/admin"]}>
        <Routes>
          <Route path="/admin" element={<AdminPanelPage />} />
          <Route path="/admin/login" element={<p>Formulario de login</p>} />
        </Routes>
      </MemoryRouter>
    );

    expect(await screen.findByText("Formulario de login")).toBeInTheDocument();
  });
});
