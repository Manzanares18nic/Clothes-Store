import { afterEach, describe, expect, it, vi } from "vitest";

import { registrarEvento } from "./api";

describe("eventos públicos", () => {
  afterEach(() => {
    vi.unstubAllGlobals();
  });

  it("envía el origen en ?src y no incluye datos personales", async () => {
    const fetchSimulado = vi.fn().mockResolvedValue({ ok: true });
    vi.stubGlobal("fetch", fetchSimulado);

    await registrarEvento({
      tipo: "pedir_whatsapp",
      prenda_id: "00000000-0000-4000-8000-000000000001",
      origen: "qr",
    });

    expect(fetchSimulado).toHaveBeenCalledTimes(1);
    const [url, opciones] = fetchSimulado.mock.calls[0];
    expect(url).toBe("/api/publico/eventos?src=qr");
    expect(JSON.parse(opciones.body)).toEqual({
      tipo: "pedir_whatsapp",
      prenda_id: "00000000-0000-4000-8000-000000000001",
    });
  });

  it("usa el origen directo por defecto", async () => {
    const fetchSimulado = vi.fn().mockResolvedValue({ ok: true });
    vi.stubGlobal("fetch", fetchSimulado);

    await registrarEvento({ tipo: "faq_abierta" });

    expect(fetchSimulado.mock.calls[0][0]).toBe(
      "/api/publico/eventos?src=directo"
    );
  });
});
