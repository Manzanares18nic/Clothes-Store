import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { beforeEach, describe, expect, it, vi } from "vitest";

import * as adminApi from "../../lib/adminApi";
import type {
  ConfiguracionAdmin,
  FaqAdmin,
  HistorialConfiguracion,
} from "../../lib/adminApi";
import { ConfiguracionPanel } from "./ConfiguracionPanel";

vi.mock("../../lib/adminApi", () => ({
  obtenerConfiguracion: vi.fn(),
  guardarConfiguracion: vi.fn(),
  obtenerHistorialConfiguracion: vi.fn(),
  listarFaqs: vi.fn(),
  crearFaq: vi.fn(),
  actualizarFaq: vi.fn(),
  borrarFaq: vi.fn(),
}));

const HORARIO = {
  lunes: { abre: "08:00", cierra: "21:30" },
  martes: { abre: "08:00", cierra: "21:30" },
  miercoles: { abre: "08:00", cierra: "21:30" },
  jueves: { abre: "08:00", cierra: "21:30" },
  viernes: { abre: "08:00", cierra: "21:30" },
  sabado: { abre: "08:00", cierra: "21:30" },
  domingo: { abre: "10:00", cierra: "21:00" },
};

const CONFIG: ConfiguracionAdmin = {
  apartado_horas: 4,
  horario: HORARIO,
  anticipo_requerido_general: false,
  texto_politica_devoluciones: "Solo por defecto.",
  telefono_whatsapp: "50586352230",
  direccion: "Villa Holanda, Masaya",
};

const FAQ: FaqAdmin = {
  id: "00000000-0000-4000-8000-000000000201",
  pregunta: "¿Cómo funciona el apartado?",
  respuesta: "Por 4 horas.",
  orden: 3,
  activa: true,
};

const HISTORIAL: HistorialConfiguracion = {
  id: "00000000-0000-4000-8000-000000000202",
  clave: "apartado_horas",
  valor_anterior: 4,
  valor_nuevo: 6,
  cambiado_en: "2026-12-14T18:00:00Z",
};

describe("configuración editable", () => {
  beforeEach(() => {
    vi.clearAllMocks();
    vi.mocked(adminApi.obtenerConfiguracion).mockResolvedValue(CONFIG);
    vi.mocked(adminApi.obtenerHistorialConfiguracion).mockResolvedValue([
      HISTORIAL,
    ]);
    vi.mocked(adminApi.listarFaqs).mockResolvedValue([FAQ]);
    vi.mocked(adminApi.guardarConfiguracion).mockImplementation(
      async (datos) => datos
    );
    vi.mocked(adminApi.crearFaq).mockResolvedValue({
      id: "00000000-0000-4000-8000-000000000203",
      pregunta: "¿Nueva pregunta?",
      respuesta: "Nueva respuesta.",
      orden: 10,
      activa: true,
    });
    vi.mocked(adminApi.actualizarFaq).mockImplementation(async (id, cambios) => ({
      ...FAQ,
      id,
      ...cambios,
    }));
  });

  it("guarda la configuración y audita los cambios", async () => {
    render(<ConfiguracionPanel />);

    expect(
      await screen.findByText("Historial de cambios")
    ).toBeInTheDocument();
    expect(screen.getByText("4 → 6")).toBeInTheDocument();

    fireEvent.change(screen.getByLabelText("Plazo de apartado (horas)"), {
      target: { value: "5" },
    });
    fireEvent.click(
      screen.getByRole("button", { name: "Guardar configuración" })
    );

    await waitFor(() =>
      expect(adminApi.guardarConfiguracion).toHaveBeenCalledWith(
        expect.objectContaining({ apartado_horas: 5 })
      )
    );
    expect(
      await screen.findByText("Configuración guardada y auditada.")
    ).toBeInTheDocument();
  });

  it("agrega y edita preguntas frecuentes", async () => {
    render(<ConfiguracionPanel />);

    await screen.findByDisplayValue("¿Cómo funciona el apartado?");
    fireEvent.change(screen.getByLabelText("Nueva pregunta"), {
      target: { value: "¿Nueva pregunta?" },
    });
    fireEvent.change(
      screen.getByLabelText("Respuesta inicial (puede quedar vacía)"),
      { target: { value: "Nueva respuesta." } }
    );
    fireEvent.click(
      screen.getByRole("button", { name: "Agregar pregunta" })
    );

    await waitFor(() =>
      expect(adminApi.crearFaq).toHaveBeenCalledWith({
        pregunta: "¿Nueva pregunta?",
        respuesta: "Nueva respuesta.",
        activa: true,
      })
    );
    expect(
      await screen.findByDisplayValue("¿Nueva pregunta?")
    ).toBeInTheDocument();

    const pregunta = screen.getAllByLabelText("Pregunta")[0];
    fireEvent.change(pregunta, {
      target: { value: "¿Cómo funciona el apartado ahora?" },
    });
    fireEvent.click(
      screen.getAllByRole("button", { name: "Guardar pregunta" })[0]
    );

    await waitFor(() =>
      expect(adminApi.actualizarFaq).toHaveBeenCalledWith(
        FAQ.id,
        expect.objectContaining({
          pregunta: "¿Cómo funciona el apartado ahora?",
        })
      )
    );
  });
});
