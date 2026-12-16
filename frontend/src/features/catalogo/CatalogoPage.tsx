import { useEffect, useMemo, useState } from "react";

import type {
  ConfiguracionPublica,
  FaqPublica,
  OrigenEvento,
  PrendaPublica,
} from "../../lib/api";
import {
  obtenerConfiguracion,
  obtenerCategorias,
  obtenerFaq,
  obtenerPrendas,
} from "../../lib/api";
import { normalizarTexto } from "../../lib/texto";
import { FaqSection } from "../faq/FaqSection";
import { PrendaCard } from "./PrendaCard";
import {
  DISPONIBILIDADES,
  SEXOS,
  TALLAS,
  etiquetaCategoria,
  etiquetaSexo,
  type Disponibilidad,
} from "./constantes";
import estilos from "./catalogo.module.css";

function leerOrigen(): OrigenEvento {
  const valor = new URLSearchParams(window.location.search).get("src");
  return valor === "wa" || valor === "qr" || valor === "directo"
    ? valor
    : "directo";
}

function formatearDia(dia: string): string {
  return dia.charAt(0).toLocaleUpperCase("es") + dia.slice(1);
}

export function CatalogoPage() {
  const [prendas, setPrendas] = useState<PrendaPublica[]>([]);
  const [configuracion, setConfiguracion] =
    useState<ConfiguracionPublica | null>(null);
  const [faqs, setFaqs] = useState<FaqPublica[]>([]);
  const [categorias, setCategorias] = useState<string[]>([]);
  const [cargando, setCargando] = useState(true);
  const [error, setError] = useState("");
  const [errorActualizacion, setErrorActualizacion] = useState("");
  const [intento, setIntento] = useState(0);

  const [busqueda, setBusqueda] = useState("");
  const [talla, setTalla] = useState("");
  const [categoria, setCategoria] = useState("");
  const [sexo, setSexo] = useState("");
  const [disponibilidad, setDisponibilidad] =
    useState<Disponibilidad>("todas");
  const [filtrosAbiertos, setFiltrosAbiertos] = useState(
    () =>
      typeof window.matchMedia !== "function" ||
      window.matchMedia("(min-width: 900px)").matches
  );

  useEffect(() => {
    let activo = true;
    setCargando(true);
    setError("");

    Promise.all([
      obtenerPrendas(),
      obtenerConfiguracion(),
      obtenerFaq(),
      obtenerCategorias(),
    ])
      .then(([prendasApi, configuracionApi, faqsApi, categoriasApi]) => {
        if (!activo) return;
        setPrendas(prendasApi);
        setConfiguracion(configuracionApi);
        setFaqs(faqsApi);
        setCategorias(categoriasApi);
      })
      .catch(() => {
        if (!activo) return;
        setError(
          "No pudimos cargar el catálogo. Revisá tu conexión e intentá de nuevo."
        );
      })
      .finally(() => {
        if (activo) setCargando(false);
      });

    return () => {
      activo = false;
    };
  }, [intento]);

  useEffect(() => {
    let activo = true;
    let cargandoPrendas = false;

    async function actualizarPrendas() {
      if (
        !activo ||
        cargandoPrendas ||
        document.visibilityState === "hidden"
      ) {
        return;
      }

      cargandoPrendas = true;
      try {
        const prendasActualizadas = await obtenerPrendas();
        if (activo) {
          setPrendas(prendasActualizadas);
          setErrorActualizacion("");
        }
      } catch {
        if (activo) {
          setErrorActualizacion(
            "No pudimos actualizar el catálogo; se volverá a intentar."
          );
        }
      } finally {
        cargandoPrendas = false;
      }
    }

    const intervalo = window.setInterval(() => {
      void actualizarPrendas();
    }, 5000);
    const alCambiarVisibilidad = () => {
      if (document.visibilityState === "visible") {
        void actualizarPrendas();
      }
    };
    window.addEventListener("focus", actualizarPrendas);
    document.addEventListener("visibilitychange", alCambiarVisibilidad);

    return () => {
      activo = false;
      window.clearInterval(intervalo);
      window.removeEventListener("focus", actualizarPrendas);
      document.removeEventListener("visibilitychange", alCambiarVisibilidad);
    };
  }, []);

  const origen = useMemo(leerOrigen, []);

  const prendasFiltradas = useMemo(() => {
    const texto = normalizarTexto(busqueda);
    return prendas.filter((prenda) => {
      if (talla && prenda.talla !== talla) return false;
      if (categoria && prenda.categoria !== categoria) return false;
      if (sexo && prenda.sexo !== sexo) return false;
      if (disponibilidad !== "todas" && prenda.estado !== disponibilidad) {
        return false;
      }
      if (texto && !normalizarTexto(prenda.nombre).includes(texto)) {
        return false;
      }
      return true;
    });
  }, [prendas, busqueda, talla, categoria, sexo, disponibilidad]);

  return (
    <div className={estilos.pagina}>
      <header className={estilos.encabezado}>
        <div className={estilos.encabezadoTexto}>
          <p className={estilos.etiquetaNegocio}>Villa Holanda, Masaya</p>
          <h1 className={estilos.tituloPrincipal}>
            Pulpería Ciber Villa Holanda
          </h1>
          <p className={estilos.descripcion}>
            Ropa disponible en la sala del local. Apartá por WhatsApp y recogé
            en efectivo.
          </p>
        </div>

        {configuracion && (
          <div className={estilos.infoNegocio}>
            <p>{configuracion.direccion}</p>
            <details>
              <summary>Horario de atención</summary>
              <ul>
                {Object.entries(configuracion.horario).map(([dia, horario]) => (
                  <li key={dia}>
                    {formatearDia(dia)}: {horario.abre}–{horario.cierra}
                  </li>
                ))}
              </ul>
            </details>
          </div>
        )}
      </header>

      <main>
        <section className={estilos.catalogo} aria-labelledby="catalogo-titulo">
          <div className={estilos.catalogoEncabezado}>
            <h2 id="catalogo-titulo">Catálogo de ropa</h2>
            {!cargando && !error && (
              <p className={estilos.contador}>
                {prendasFiltradas.length}{" "}
                {prendasFiltradas.length === 1 ? "prenda" : "prendas"}
              </p>
            )}
          </div>

          <label className={`${estilos.campo} ${estilos.busqueda}`}>
            <span>Buscar por nombre</span>
            <input
              type="search"
              value={busqueda}
              onChange={(evento) => setBusqueda(evento.target.value)}
              placeholder="Ej. camisa"
            />
          </label>

          <details
            className={estilos.filtrosPlegables}
            open={filtrosAbiertos}
            onToggle={(evento) =>
              setFiltrosAbiertos(evento.currentTarget.open)
            }
          >
            <summary>
              Filtros de talla, categoría, público y disponibilidad
            </summary>
            <div className={estilos.filtros}>
              <label className={estilos.campo}>
                <span>Talla</span>
                <select
                  value={talla}
                  onChange={(evento) => setTalla(evento.target.value)}
                >
                  <option value="">Todas las tallas</option>
                  {TALLAS.map((valor) => (
                    <option key={valor} value={valor}>
                      {valor}
                    </option>
                  ))}
                </select>
              </label>

              <label className={estilos.campo}>
                <span>Categoría</span>
                <select
                  value={categoria}
                  onChange={(evento) => setCategoria(evento.target.value)}
                >
                  <option value="">Todas las categorías</option>
                  {categorias.map((valor) => (
                    <option key={valor} value={valor}>
                      {etiquetaCategoria(valor)}
                    </option>
                  ))}
                </select>
              </label>

              <label className={estilos.campo}>
                <span>Para</span>
                <select
                  value={sexo}
                  onChange={(evento) => setSexo(evento.target.value)}
                >
                  <option value="">Todos</option>
                  {SEXOS.map((valor) => (
                    <option key={valor} value={valor}>
                      {etiquetaSexo(valor)}
                    </option>
                  ))}
                </select>
              </label>

              <label className={estilos.campo}>
                <span>Disponibilidad</span>
                <select
                  value={disponibilidad}
                  onChange={(evento) =>
                    setDisponibilidad(evento.target.value as Disponibilidad)
                  }
                >
                  {DISPONIBILIDADES.map((opcion) => (
                    <option key={opcion.valor} value={opcion.valor}>
                      {opcion.etiqueta}
                    </option>
                  ))}
                </select>
              </label>
            </div>
          </details>

          {errorActualizacion && (
            <p className={estilos.avisoActualizacion} role="status">
              {errorActualizacion}
            </p>
          )}

          {cargando && <p className={estilos.aviso}>Cargando catálogo…</p>}

          {!cargando && error && (
            <div className={estilos.error} role="alert">
              <p>{error}</p>
              <button
                type="button"
                className={estilos.botonReintentar}
                onClick={() => setIntento((valor) => valor + 1)}
              >
                Reintentar
              </button>
            </div>
          )}

          {!cargando && !error && prendasFiltradas.length === 0 && (
            <p className={estilos.aviso}>
              No encontramos prendas con esos filtros. Probá con otra búsqueda.
            </p>
          )}

          {!cargando && !error && prendasFiltradas.length > 0 && (
            <ul className={estilos.grilla}>
              {prendasFiltradas.map((prenda) => (
                <PrendaCard
                  key={prenda.id}
                  prenda={prenda}
                  telefono={configuracion?.telefono_whatsapp ?? ""}
                  origen={origen}
                />
              ))}
            </ul>
          )}
        </section>

        {!cargando && !error && configuracion && (
          <FaqSection
            faqs={faqs}
            origen={origen}
          />
        )}
      </main>

      {configuracion && (
        <footer className={estilos.pie}>
          <p>{configuracion.direccion}</p>
        </footer>
      )}
    </div>
  );
}
