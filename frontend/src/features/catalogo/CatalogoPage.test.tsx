import {
  fireEvent,
  render,
  screen,
  waitFor,
  within,
} from "@testing-library/react";
import { beforeEach, describe, expect, it, vi } from "vitest";

import * as api from "../../lib/api";
import { CatalogoPage } from "./CatalogoPage";

vi.mock("../../lib/api", () => ({
  obtenerPrendas: vi.fn(),
  obtenerCategorias: vi.fn(),
  obtenerConfiguracion: vi.fn(),
  obtenerFaq: vi.fn(),
  registrarEvento: vi.fn(),
}));

const CONFIGURACION: api.ConfiguracionPublica = {
  telefono_whatsapp: "50586352230",
  direccion: "Del colegio El Buen Pastor, 75 varas al norte, Masaya",
  horario: {
    lunes: { abre: "08:00", cierra: "21:30" },
    domingo: { abre: "10:00", cierra: "21:00" },
  },
  apartado_horas: 4,
};

const PRENDAS: api.PrendaPublica[] = [
  {
    id: "00000000-0000-4000-8000-000000000001",
    codigo: "CVH-0001",
    nombre: "Camisa azul",
    talla: "M",
    precio: 450,
    categoria: "camisas",
    sexo: "hombre",
    estado: "disponible",
    foto_url: null,
  },
  {
    id: "00000000-0000-4000-8000-000000000002",
    codigo: "CVH-0002",
    nombre: "Vestido rojo",
    talla: "S",
    precio: 800,
    categoria: "vestidos",
    sexo: "mujer",
    estado: "apartada",
    foto_url: null,
  },
  {
    id: "00000000-0000-4000-8000-000000000003",
    codigo: "CVH-0003",
    nombre: "Bebé navideño",
    talla: "M",
    precio: 300,
    categoria: "niños",
    sexo: "unisex",
    estado: "disponible",
    foto_url: null,
  },
];

const FAQS: api.FaqPublica[] = [
  {
    id: "00000000-0000-4000-8000-000000000010",
    pregunta: "¿Cómo funciona el apartado?",
    respuesta: "Escribinos por WhatsApp y te lo apartamos por 4 horas.",
    orden: 1,
  },
  {
    id: "00000000-0000-4000-8000-000000000011",
    pregunta: "Pregunta sin respuesta",
    respuesta: "   ",
    orden: 2,
  },
];

function prepararApi() {
  vi.mocked(api.obtenerPrendas).mockResolvedValue(PRENDAS);
  vi.mocked(api.obtenerCategorias).mockResolvedValue([
    "camisas",
    "vestidos",
    "niños",
  ]);
  vi.mocked(api.obtenerConfiguracion).mockResolvedValue(CONFIGURACION);
  vi.mocked(api.obtenerFaq).mockResolvedValue(FAQS);
  vi.mocked(api.registrarEvento).mockResolvedValue(undefined);
}

describe("catálogo público", () => {
  beforeEach(() => {
    vi.clearAllMocks();
    prepararApi();
  });

  it("muestra las prendas y la etiqueta de apartada", async () => {
    render(<CatalogoPage />);

    expect(await screen.findByText("Camisa azul")).toBeInTheDocument();
    expect(screen.getByText("Vestido rojo")).toBeInTheDocument();
    expect(screen.getByText("Apartado")).toBeInTheDocument();
    expect(screen.queryByText(/vendida/i)).not.toBeInTheDocument();

    const tarjetaApartada = screen.getByText("Vestido rojo").closest("li");
    if (!tarjetaApartada) throw new Error("No se encontró la tarjeta apartada.");
    expect(
      within(tarjetaApartada).queryByRole("link", {
        name: "Apartar por WhatsApp",
      })
    ).not.toBeInTheDocument();
    expect(
      within(tarjetaApartada).getByText(
        "Apartada temporalmente."
      )
    ).toBeInTheDocument();
  });

  it("actualiza las prendas cuando la pestaña vuelve a tener foco", async () => {
    render(<CatalogoPage />);
    expect(await screen.findByText("Vestido rojo")).toBeInTheDocument();

    vi.mocked(api.obtenerPrendas).mockResolvedValueOnce([PRENDAS[0]]);
    window.dispatchEvent(new Event("focus"));

    await waitFor(() =>
      expect(screen.queryByText("Vestido rojo")).not.toBeInTheDocument()
    );
    expect(api.obtenerPrendas).toHaveBeenCalledTimes(2);
  });

  it("filtra por talla y por nombre sin distinguir tildes", async () => {
    render(<CatalogoPage />);

    await screen.findByText("Camisa azul");

    fireEvent.change(screen.getByLabelText("Talla"), {
      target: { value: "M" },
    });
    expect(screen.getByText("Camisa azul")).toBeInTheDocument();
    expect(screen.getByText("Bebé navideño")).toBeInTheDocument();
    expect(screen.queryByText("Vestido rojo")).not.toBeInTheDocument();

    fireEvent.change(screen.getByLabelText("Buscar por nombre"), {
      target: { value: "BEBE" },
    });

    expect(screen.getByText("Bebé navideño")).toBeInTheDocument();
    expect(screen.queryByText("Camisa azul")).not.toBeInTheDocument();
  });

  it("filtra por disponibilidad", async () => {
    render(<CatalogoPage />);

    await screen.findByText("Camisa azul");

    fireEvent.change(screen.getByLabelText("Disponibilidad"), {
      target: { value: "apartada" },
    });

    expect(screen.getByText("Vestido rojo")).toBeInTheDocument();
    expect(screen.queryByText("Camisa azul")).not.toBeInTheDocument();
  });

  it("arma el enlace de WhatsApp y registra el evento al pedir", async () => {
    render(<CatalogoPage />);

    const enlaces = await screen.findAllByRole("link", {
      name: "Apartar por WhatsApp",
    });
    const enlace = enlaces[0];
    const href = enlace.getAttribute("href") ?? "";

    expect(href).toContain("https://wa.me/50586352230?text=");
    expect(decodeURIComponent(href)).toContain(
      "prenda CVH-0001: Camisa azul (talla M, C$450)"
    );

    enlace.addEventListener("click", (evento) => evento.preventDefault());
    fireEvent.click(enlace);

    await waitFor(() =>
      expect(api.registrarEvento).toHaveBeenCalledWith({
        tipo: "pedir_whatsapp",
        prenda_id: "00000000-0000-4000-8000-000000000001",
        origen: "directo",
      })
    );
  });

  it("oculta preguntas sin respuesta y registra al abrir una FAQ", async () => {
    render(<CatalogoPage />);

    const pregunta = await screen.findByRole("button", {
      name: /¿Cómo funciona el apartado?/,
    });

    expect(
      screen.queryByText("Pregunta sin respuesta")
    ).not.toBeInTheDocument();

    fireEvent.click(pregunta);

    expect(
      screen.getByText("Escribinos por WhatsApp y te lo apartamos por 4 horas.")
    ).toBeInTheDocument();
    expect(api.registrarEvento).toHaveBeenCalledWith({
      tipo: "faq_abierta",
      origen: "directo",
    });
  });

  it("muestra un error y permite reintentar", async () => {
    vi.mocked(api.obtenerPrendas).mockRejectedValueOnce(
      new Error("sin conexión")
    );

    render(<CatalogoPage />);

    expect(await screen.findByRole("alert")).toHaveTextContent(
      /No pudimos cargar el catálogo/
    );

    fireEvent.click(screen.getByRole("button", { name: "Reintentar" }));

    expect(await screen.findByText("Camisa azul")).toBeInTheDocument();
  });
});
