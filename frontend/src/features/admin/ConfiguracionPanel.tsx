import { useEffect, useState, type FormEvent } from "react";

import type {
  CambiosFaq,
  ConfiguracionAdmin,
  FaqAdmin,
  HistorialConfiguracion,
} from "../../lib/adminApi";
import {
  actualizarFaq,
  borrarFaq,
  crearFaq,
  guardarConfiguracion,
  listarFaqs,
  obtenerConfiguracion,
  obtenerHistorialConfiguracion,
} from "../../lib/adminApi";
import { formatearFechaHora } from "../../lib/fechas";
import { mensajeDeError } from "../../lib/http";
import { MensajeTemporal } from "./MensajeTemporal";
import estilos from "./panel.module.css";

const DIAS = [
  "lunes",
  "martes",
  "miercoles",
  "jueves",
  "viernes",
  "sabado",
  "domingo",
] as const;

const ETIQUETAS_DIA: Record<string, string> = {
  lunes: "Lunes",
  martes: "Martes",
  miercoles: "Miércoles",
  jueves: "Jueves",
  viernes: "Viernes",
  sabado: "Sábado",
  domingo: "Domingo",
};

const ETIQUETAS_CLAVE: Record<string, string> = {
  apartado_horas: "Plazo de apartado (horas)",
  horario: "Horario por día",
  anticipo_requerido_general: "Anticipo general",
  texto_politica_devoluciones: "Política de devoluciones",
  telefono_whatsapp: "WhatsApp",
  direccion: "Dirección",
};

function resumirValor(valor: unknown): string {
  if (valor === null || valor === undefined) return "Sin valor";
  if (typeof valor === "boolean") return valor ? "Sí" : "No";
  if (typeof valor === "string" || typeof valor === "number") {
    return String(valor);
  }
  return JSON.stringify(valor);
}

interface ItemFaqProps {
  faq: FaqAdmin;
  alGuardar: (faq: FaqAdmin) => void;
  alBorrar: (id: string) => void;
}

function ItemFaq({ faq, alGuardar, alBorrar }: ItemFaqProps) {
  const [pregunta, setPregunta] = useState(faq.pregunta);
  const [respuesta, setRespuesta] = useState(faq.respuesta);
  const [orden, setOrden] = useState(String(faq.orden));
  const [activa, setActiva] = useState(faq.activa);
  const [guardando, setGuardando] = useState(false);
  const [error, setError] = useState("");

  async function guardar(evento: FormEvent) {
    evento.preventDefault();
    setGuardando(true);
    setError("");
    const cambios: CambiosFaq = {
      pregunta: pregunta.trim(),
      respuesta: respuesta.trim(),
      orden: Number(orden),
      activa,
    };
    try {
      alGuardar(await actualizarFaq(faq.id, cambios));
    } catch (fallo) {
      setError(mensajeDeError(fallo));
    } finally {
      setGuardando(false);
    }
  }

  async function eliminar() {
    if (!window.confirm(`¿Borrar la pregunta “${faq.pregunta}”?`)) return;
    setGuardando(true);
    setError("");
    try {
      await borrarFaq(faq.id);
      alBorrar(faq.id);
    } catch (fallo) {
      setError(mensajeDeError(fallo));
      setGuardando(false);
    }
  }

  return (
    <form className={estilos.faqItem} onSubmit={guardar}>
      <label className={estilos.campo}>
        <span>Pregunta</span>
        <input
          type="text"
          required
          maxLength={500}
          value={pregunta}
          onChange={(evento) => setPregunta(evento.target.value)}
        />
      </label>
      <label className={estilos.campo}>
        <span>Respuesta (vacía = no se muestra al público)</span>
        <textarea
          maxLength={5000}
          value={respuesta}
          onChange={(evento) => setRespuesta(evento.target.value)}
        />
      </label>
      <div className={estilos.formularioGrid}>
        <label className={estilos.campo}>
          <span>Orden</span>
          <input
            type="number"
            min={0}
            value={orden}
            onChange={(evento) => setOrden(evento.target.value)}
          />
        </label>
        <label className={estilos.checkbox}>
          <input
            type="checkbox"
            checked={activa}
            onChange={(evento) => setActiva(evento.target.checked)}
          />
          Activa
        </label>
      </div>

      {error && (
        <p className={estilos.error} role="alert">
          {error}
        </p>
      )}

      <div className={estilos.accionesForm}>
        <button
          type="submit"
          className={estilos.boton}
          disabled={guardando}
        >
          Guardar pregunta
        </button>
        <button
          type="button"
          className={estilos.botonPeligro}
          disabled={guardando}
          onClick={() => void eliminar()}
        >
          Borrar
        </button>
      </div>
    </form>
  );
}

export function ConfiguracionPanel() {
  const [config, setConfig] = useState<ConfiguracionAdmin | null>(null);
  const [historial, setHistorial] = useState<HistorialConfiguracion[]>([]);
  const [faqs, setFaqs] = useState<FaqAdmin[]>([]);
  const [cargando, setCargando] = useState(true);
  const [guardando, setGuardando] = useState(false);
  const [error, setError] = useState("");
  const [mensaje, setMensaje] = useState("");

  const [nuevaPregunta, setNuevaPregunta] = useState("");
  const [nuevaRespuesta, setNuevaRespuesta] = useState("");
  const [creandoFaq, setCreandoFaq] = useState(false);

  async function cargar() {
    setCargando(true);
    setError("");
    try {
      const [configApi, historialApi, faqsApi] = await Promise.all([
        obtenerConfiguracion(),
        obtenerHistorialConfiguracion(),
        listarFaqs(),
      ]);
      setConfig(configApi);
      setHistorial(historialApi);
      setFaqs(faqsApi);
    } catch (fallo) {
      setError(mensajeDeError(fallo));
    } finally {
      setCargando(false);
    }
  }

  useEffect(() => {
    void cargar();
  }, []);

  function cambiarHorario(
    dia: string,
    campo: "abre" | "cierra",
    valor: string
  ) {
    setConfig((actual) =>
      actual
        ? {
            ...actual,
            horario: {
              ...actual.horario,
              [dia]: { ...actual.horario[dia], [campo]: valor },
            },
          }
        : actual
    );
  }

  async function guardar(evento: FormEvent) {
    evento.preventDefault();
    if (!config) return;

    setGuardando(true);
    setError("");
    setMensaje("");
    try {
      const guardada = await guardarConfiguracion(config);
      setConfig(guardada);
      setHistorial(await obtenerHistorialConfiguracion());
      setMensaje("Configuración guardada y auditada.");
    } catch (fallo) {
      setError(mensajeDeError(fallo));
    } finally {
      setGuardando(false);
    }
  }

  async function agregarFaq(evento: FormEvent) {
    evento.preventDefault();
    setCreandoFaq(true);
    setError("");
    setMensaje("");
    try {
      const creada = await crearFaq({
        pregunta: nuevaPregunta.trim(),
        respuesta: nuevaRespuesta.trim(),
        activa: true,
      });
      setFaqs((actual) => [...actual, creada]);
      setNuevaPregunta("");
      setNuevaRespuesta("");
      setMensaje("Pregunta agregada. Si la respuesta está vacía, no se publica.");
    } catch (fallo) {
      setError(mensajeDeError(fallo));
    } finally {
      setCreandoFaq(false);
    }
  }

  function actualizarFaqLocal(actualizada: FaqAdmin) {
    setFaqs((actual) =>
      actual.map((faq) => (faq.id === actualizada.id ? actualizada : faq))
    );
    setMensaje("Pregunta actualizada.");
  }

  function quitarFaqLocal(id: string) {
    setFaqs((actual) => actual.filter((faq) => faq.id !== id));
    setMensaje("Pregunta borrada.");
  }

  if (cargando && !config) {
    return (
      <section className={estilos.seccion}>
        <p className={estilos.vacio}>Cargando configuración…</p>
      </section>
    );
  }

  return (
    <section
      className={estilos.seccion}
      aria-labelledby="configuracion-titulo"
    >
      <div className={estilos.seccionCabecera}>
        <h2 id="configuracion-titulo" className={estilos.seccionTitulo}>
          Configuración
        </h2>
      </div>

      <p className={estilos.advertencia}>
        Cada cambio queda con fecha, valor anterior y valor nuevo. El catálogo
        usa estos valores; el código solo guarda respaldos para la primera carga.
      </p>

      {mensaje && (
        <MensajeTemporal mensaje={mensaje} alCerrar={() => setMensaje("")} />
      )}
      {error && (
        <p className={estilos.error} role="alert">
          {error}
        </p>
      )}

      {config && (
        <form className={estilos.formulario} onSubmit={guardar}>
          <h3 className={estilos.formularioTitulo}>Datos del negocio</h3>
          <div className={estilos.formularioGrid}>
            <label className={estilos.campo}>
              <span>Plazo de apartado (horas)</span>
              <input
                type="number"
                min={1}
                max={168}
                value={config.apartado_horas}
                onChange={(evento) =>
                  setConfig({
                    ...config,
                    apartado_horas: Number(evento.target.value),
                  })
                }
              />
            </label>
            <label className={estilos.campo}>
              <span>WhatsApp (solo dígitos)</span>
              <input
                type="tel"
                inputMode="tel"
                pattern="[0-9]{8,15}"
                value={config.telefono_whatsapp}
                onChange={(evento) =>
                  setConfig({
                    ...config,
                    telefono_whatsapp: evento.target.value,
                  })
                }
              />
            </label>
            <label className={estilos.campo}>
              <span>Dirección</span>
              <input
                type="text"
                maxLength={300}
                value={config.direccion}
                onChange={(evento) =>
                  setConfig({ ...config, direccion: evento.target.value })
                }
              />
            </label>
            <label className={estilos.checkbox}>
              <input
                type="checkbox"
                checked={config.anticipo_requerido_general}
                onChange={(evento) =>
                  setConfig({
                    ...config,
                    anticipo_requerido_general: evento.target.checked,
                  })
                }
              />
              Exigir anticipo a todos los apartados
            </label>
          </div>

          <label className={estilos.campo}>
            <span>Política de devoluciones</span>
            <textarea
              maxLength={2000}
              value={config.texto_politica_devoluciones}
              onChange={(evento) =>
                setConfig({
                  ...config,
                  texto_politica_devoluciones: evento.target.value,
                })
              }
            />
          </label>

          <h3 className={estilos.formularioTitulo}>Horario por día</h3>
          <div className={estilos.horario}>
            {DIAS.map((dia) => (
              <div key={dia} className={estilos.horarioFila}>
                <span>{ETIQUETAS_DIA[dia]}</span>
                <label className={estilos.campo}>
                  <span>Abre</span>
                  <input
                    type="time"
                    value={config.horario[dia].abre}
                    onChange={(evento) =>
                      cambiarHorario(dia, "abre", evento.target.value)
                    }
                  />
                </label>
                <label className={estilos.campo}>
                  <span>Cierra</span>
                  <input
                    type="time"
                    value={config.horario[dia].cierra}
                    onChange={(evento) =>
                      cambiarHorario(dia, "cierra", evento.target.value)
                    }
                  />
                </label>
              </div>
            ))}
          </div>

          <div className={estilos.accionesForm}>
            <button
              type="submit"
              className={estilos.boton}
              disabled={guardando}
            >
              {guardando ? "Guardando…" : "Guardar configuración"}
            </button>
          </div>
        </form>
      )}

      <section className={estilos.bloque}>
        <h3 className={estilos.formularioTitulo}>Historial de cambios</h3>
        {historial.length === 0 ? (
          <p className={estilos.vacio}>Todavía no hay cambios registrados.</p>
        ) : (
          <ul className={estilos.listaSimple}>
            {historial.map((cambio) => (
              <li key={cambio.id} className={estilos.filaLista}>
                <div>
                  <strong>
                    {ETIQUETAS_CLAVE[cambio.clave] ?? cambio.clave}
                  </strong>
                  <p>
                    {resumirValor(cambio.valor_anterior)} →{" "}
                    {resumirValor(cambio.valor_nuevo)}
                  </p>
                </div>
                <span>{formatearFechaHora(cambio.cambiado_en)}</span>
              </li>
            ))}
          </ul>
        )}
      </section>

      <section className={estilos.bloque}>
        <h3 className={estilos.formularioTitulo}>Preguntas frecuentes</h3>

        <form className={estilos.faqItem} onSubmit={agregarFaq}>
          <label className={estilos.campo}>
            <span>Nueva pregunta</span>
            <input
              type="text"
              required
              maxLength={500}
              value={nuevaPregunta}
              onChange={(evento) => setNuevaPregunta(evento.target.value)}
            />
          </label>
          <label className={estilos.campo}>
            <span>Respuesta inicial (puede quedar vacía)</span>
            <textarea
              maxLength={5000}
              value={nuevaRespuesta}
              onChange={(evento) => setNuevaRespuesta(evento.target.value)}
            />
          </label>
          <div className={estilos.accionesForm}>
            <button
              type="submit"
              className={estilos.boton}
              disabled={creandoFaq}
            >
              {creandoFaq ? "Agregando…" : "Agregar pregunta"}
            </button>
          </div>
        </form>

        <ul className={estilos.listaFaqs}>
          {faqs.map((faq) => (
            <li key={faq.id}>
              <ItemFaq
                faq={faq}
                alGuardar={actualizarFaqLocal}
                alBorrar={quitarFaqLocal}
              />
            </li>
          ))}
        </ul>
      </section>
    </section>
  );
}
