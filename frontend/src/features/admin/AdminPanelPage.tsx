import { useEffect, useMemo, useState, type FormEvent } from "react";
import { Navigate, useNavigate } from "react-router-dom";

import type {
  ApartadoAdmin,
  ClienteHistorial,
  OrigenApartado,
  PrendaAdmin,
} from "../../lib/adminApi";
import {
  actualizarCliente,
  borrarCliente,
  buscarCliente,
  buscarPrendas,
  cerrarApartado,
  cerrarSesion,
  crearApartado,
  extenderApartado,
  listarApartados,
  marcarAnticipo,
  obtenerSesion,
  registrarVenta,
} from "../../lib/adminApi";
import {
  etiquetaEstado,
  etiquetaOrigen,
  formatearFechaHora,
} from "../../lib/fechas";
import { ErrorHttp, mensajeDeError } from "../../lib/http";
import { normalizarTexto } from "../../lib/texto";
import { etiquetaCategoria, etiquetaSexo } from "../catalogo/constantes";
import { CalendarioPanel } from "./CalendarioPanel";
import { ConfiguracionPanel } from "./ConfiguracionPanel";
import { DashboardPanel } from "./DashboardPanel";
import { VentasPanel } from "./VentasPanel";
import estilos from "./panel.module.css";

type Vista =
  | "prendas"
  | "apartados"
  | "clientes"
  | "ventas"
  | "dashboard"
  | "calendario"
  | "configuracion";

interface FormApartado {
  nombre: string;
  telefono: string;
  origen: OrigenApartado;
  anticipo_recibido: boolean;
}

const FORMULARIO_INICIAL: FormApartado = {
  nombre: "",
  telefono: "",
  origen: "wa",
  anticipo_recibido: false,
};

const SECCIONES: Array<{ id: Vista; etiqueta: string }> = [
  { id: "prendas", etiqueta: "Prendas" },
  { id: "apartados", etiqueta: "Apartados" },
  { id: "clientes", etiqueta: "Clientes" },
  { id: "ventas", etiqueta: "Ventas" },
  { id: "dashboard", etiqueta: "Dashboard" },
  { id: "calendario", etiqueta: "Calendario" },
  { id: "configuracion", etiqueta: "Configuración" },
];

function claseBadge(estado: string): string {
  if (estado === "disponible") return estilos.badgeDisponible;
  if (estado === "apartada") return estilos.badgeApartada;
  return estilos.badgeVendida;
}

export function AdminPanelPage() {
  const navegar = useNavigate();
  const [verificando, setVerificando] = useState(true);
  const [autorizada, setAutorizada] = useState(false);

  const [vista, setVista] = useState<Vista>("prendas");
  const [prendas, setPrendas] = useState<PrendaAdmin[]>([]);
  const [apartados, setApartados] = useState<ApartadoAdmin[]>([]);
  const [cargando, setCargando] = useState(false);
  const [guardando, setGuardando] = useState(false);
  const [error, setError] = useState("");
  const [mensaje, setMensaje] = useState("");

  const [busqueda, setBusqueda] = useState("");
  const [seleccionada, setSeleccionada] = useState<PrendaAdmin | null>(null);
  const [formulario, setFormulario] =
    useState<FormApartado>(FORMULARIO_INICIAL);

  const [telefonoCliente, setTelefonoCliente] = useState("");
  const [historial, setHistorial] = useState<ClienteHistorial | null>(null);
  const [clienteError, setClienteError] = useState("");
  const [notas, setNotas] = useState("");
  const [requiereAnticipo, setRequiereAnticipo] = useState(false);

  useEffect(() => {
    let activo = true;
    obtenerSesion()
      .then(() => {
        if (activo) setAutorizada(true);
      })
      .catch(() => {
        if (activo) setAutorizada(false);
      })
      .finally(() => {
        if (activo) setVerificando(false);
      });
    return () => {
      activo = false;
    };
  }, []);

  async function cargarDatos() {
    setCargando(true);
    setError("");
    try {
      const [prendasApi, apartadosApi] = await Promise.all([
        buscarPrendas(),
        listarApartados(),
      ]);
      setPrendas(prendasApi);
      setApartados(apartadosApi);
    } catch (fallo) {
      if (fallo instanceof ErrorHttp && fallo.status === 401) {
        setAutorizada(false);
      } else {
        setError(mensajeDeError(fallo));
      }
    } finally {
      setCargando(false);
    }
  }

  useEffect(() => {
    if (autorizada) {
      void cargarDatos();
    }
  }, [autorizada]);

  const prendasFiltradas = useMemo(() => {
    const texto = normalizarTexto(busqueda);
    if (!texto) return prendas;
    return prendas.filter(
      (prenda) =>
        normalizarTexto(prenda.codigo).includes(texto) ||
        normalizarTexto(prenda.nombre).includes(texto)
    );
  }, [prendas, busqueda]);

  function abrirFormulario(prenda: PrendaAdmin) {
    setSeleccionada(prenda);
    setFormulario(FORMULARIO_INICIAL);
    setError("");
    setMensaje("");
  }

  function cancelarFormulario() {
    setSeleccionada(null);
    setFormulario(FORMULARIO_INICIAL);
  }

  async function crear(evento: FormEvent) {
    evento.preventDefault();
    if (!seleccionada) return;

    setGuardando(true);
    setError("");
    setMensaje("");
    try {
      const creado = await crearApartado({
        prenda_id: seleccionada.id,
        nombre: formulario.nombre.trim(),
        telefono: formulario.telefono.trim(),
        origen: formulario.origen,
        anticipo_recibido: formulario.anticipo_recibido,
      });
      setMensaje(
        `Apartado creado para ${creado.nombre_cliente} hasta ${formatearFechaHora(
          creado.vence_en
        )}.`
      );
      cancelarFormulario();
      setVista("apartados");
      await cargarDatos();
    } catch (fallo) {
      setError(mensajeDeError(fallo));
    } finally {
      setGuardando(false);
    }
  }

  async function ejecutarAccion(
    accion: () => Promise<unknown>,
    exito: string
  ) {
    setGuardando(true);
    setError("");
    setMensaje("");
    try {
      await accion();
      setMensaje(exito);
      await cargarDatos();
    } catch (fallo) {
      setError(mensajeDeError(fallo));
    } finally {
      setGuardando(false);
    }
  }

  function extender(apartado: ApartadoAdmin) {
    void ejecutarAccion(
      () => extenderApartado(apartado.id),
      `Plazo extendido para ${apartado.prenda_codigo}.`
    );
  }

  function anticipo(apartado: ApartadoAdmin) {
    void ejecutarAccion(
      () => marcarAnticipo(apartado.id),
      `Anticipo marcado en ${apartado.prenda_codigo}.`
    );
  }

  function vender(prenda: PrendaAdmin) {
    const texto =
      prenda.estado === "apartada"
        ? `¿Registrar la venta de ${prenda.codigo} y cerrar su apartado?`
        : `¿Registrar la venta de ${prenda.codigo} por C$ ${prenda.precio.toLocaleString(
            "es-NI"
          )}?`;
    if (!window.confirm(texto)) return;

    void ejecutarAccion(
      () =>
        registrarVenta({
          prenda_id: prenda.id,
          apartado_id: prenda.apartado?.id ?? null,
        }),
      `Venta registrada para ${prenda.codigo}.`
    );
  }

  function venderApartado(apartado: ApartadoAdmin) {
    if (
      !window.confirm(
        `¿Registrar la venta de ${apartado.prenda_codigo} a ${apartado.nombre_cliente}?`
      )
    ) {
      return;
    }

    void ejecutarAccion(
      () =>
        registrarVenta({
          prenda_id: apartado.prenda_id,
          apartado_id: apartado.id,
        }),
      `Venta registrada para ${apartado.prenda_codigo}.`
    );
  }

  function cerrar(
    apartado: ApartadoAdmin,
    estado: "cancelada" | "no_llego"
  ) {
    const texto =
      estado === "no_llego"
        ? `¿Marcar ${apartado.prenda_codigo} como no llegó y liberar la prenda?`
        : `¿Cancelar el apartado de ${apartado.prenda_codigo} y liberar la prenda?`;
    if (!window.confirm(texto)) return;

    void ejecutarAccion(
      () => cerrarApartado(apartado.id, estado),
      estado === "no_llego"
        ? `Apartado de ${apartado.prenda_codigo} marcado como no llegó.`
        : `Apartado de ${apartado.prenda_codigo} cancelado.`
    );
  }

  async function consultarCliente(evento: FormEvent) {
    evento.preventDefault();
    setClienteError("");
    setHistorial(null);
    setGuardando(true);
    try {
      const datos = await buscarCliente(telefonoCliente);
      setHistorial(datos);
      setNotas(datos.notas ?? "");
      setRequiereAnticipo(datos.requiere_anticipo);
    } catch (fallo) {
      if (fallo instanceof ErrorHttp && fallo.status === 404) {
        setClienteError(
          "No hay historial para ese teléfono. Podés crear un apartado desde la sección Prendas."
        );
      } else {
        setClienteError(mensajeDeError(fallo));
      }
    } finally {
      setGuardando(false);
    }
  }

  async function guardarFichaCliente() {
    if (!historial) return;
    setGuardando(true);
    setClienteError("");
    setMensaje("");
    try {
      const actualizado = await actualizarCliente(historial.id, {
        requiere_anticipo: requiereAnticipo,
        notas: notas.trim() ? notas.trim() : null,
      });
      setHistorial(actualizado);
      setNotas(actualizado.notas ?? "");
      setMensaje("Ficha del cliente actualizada.");
    } catch (fallo) {
      setClienteError(mensajeDeError(fallo));
    } finally {
      setGuardando(false);
    }
  }

  async function eliminarHistorialCliente() {
    if (!historial) return;
    if (
      !window.confirm(
        `¿Borrar el historial del teléfono ${historial.telefono}? Las ventas se conservan.`
      )
    ) {
      return;
    }

    setGuardando(true);
    setMensaje("");
    try {
      await borrarCliente(historial.id);
      setHistorial(null);
      setNotas("");
      setRequiereAnticipo(false);
      setMensaje("Historial del teléfono eliminado.");
    } catch (fallo) {
      setClienteError(mensajeDeError(fallo));
    } finally {
      setGuardando(false);
    }
  }

  async function salir() {
    try {
      await cerrarSesion();
    } catch {
      // Aunque falle la red, se sale del panel en este navegador.
    }
    navegar("/admin/login", { replace: true });
  }

  if (verificando) {
    return (
      <main className={estilos.panel}>
        <p className={estilos.vacio}>Cargando panel…</p>
      </main>
    );
  }

  if (!autorizada) {
    return <Navigate to="/admin/login" replace />;
  }

  return (
    <div className={estilos.panel}>
      <header className={estilos.cabecera}>
        <div className={estilos.cabeceraTexto}>
          <p className={estilos.etiqueta}>Panel privado</p>
          <h1 className={estilos.titulo}>Pulpería Ciber Villa Holanda</h1>
          <p className={estilos.subtitulo}>
            Apartados, clientes y catálogo de la sala.
          </p>
        </div>
        <button type="button" className={estilos.botonSalir} onClick={salir}>
          Salir
        </button>
      </header>

      <nav className={estilos.navegacion} aria-label="Secciones del panel">
        {SECCIONES.map((seccion) => {
          const activa = vista === seccion.id;
          return (
            <button
              key={seccion.id}
              type="button"
              className={`${estilos.navBoton} ${
                activa ? estilos.navBotonActivo : ""
              }`}
              aria-current={activa ? "page" : undefined}
              onClick={() => setVista(seccion.id)}
            >
              {seccion.etiqueta}
            </button>
          );
        })}
      </nav>

      <main className={estilos.contenido}>
        {mensaje && (
          <p className={estilos.mensaje} role="status">
            {mensaje}
          </p>
        )}
        {error && (
          <p className={estilos.error} role="alert">
            {error}
          </p>
        )}

        {vista === "prendas" && (
          <section className={estilos.seccion} aria-labelledby="prendas-titulo">
            <div className={estilos.seccionCabecera}>
              <h2 id="prendas-titulo" className={estilos.seccionTitulo}>
                Prendas
              </h2>
              <p className={estilos.contador}>
                {prendasFiltradas.length} de {prendas.length}
              </p>
            </div>

            <label className={estilos.campo}>
              <span>Buscar por código o nombre</span>
              <input
                type="search"
                value={busqueda}
                onChange={(evento) => setBusqueda(evento.target.value)}
                placeholder="CVH-0123 o camisa"
              />
            </label>

            {seleccionada && (
              <form className={estilos.formulario} onSubmit={crear}>
                <h3 className={estilos.formularioTitulo}>
                  Nuevo apartado para {seleccionada.codigo}
                </h3>
                <div className={estilos.formularioGrid}>
                  <label className={estilos.campo}>
                    <span>Nombre del cliente</span>
                    <input
                      type="text"
                      required
                      maxLength={120}
                      value={formulario.nombre}
                      onChange={(evento) =>
                        setFormulario((actual) => ({
                          ...actual,
                          nombre: evento.target.value,
                        }))
                      }
                    />
                  </label>

                  <label className={estilos.campo}>
                    <span>Teléfono (8 dígitos)</span>
                    <input
                      type="tel"
                      inputMode="tel"
                      autoComplete="tel"
                      required
                      pattern="[0-9+() -]{8,20}"
                      placeholder="8635 2230"
                      value={formulario.telefono}
                      onChange={(evento) =>
                        setFormulario((actual) => ({
                          ...actual,
                          telefono: evento.target.value,
                        }))
                      }
                    />
                  </label>

                  <label className={estilos.campo}>
                    <span>Origen</span>
                    <select
                      value={formulario.origen}
                      onChange={(evento) =>
                        setFormulario((actual) => ({
                          ...actual,
                          origen: evento.target.value as OrigenApartado,
                        }))
                      }
                    >
                      <option value="wa">WhatsApp</option>
                      <option value="qr">QR</option>
                      <option value="directo">Directo</option>
                      <option value="desconocido">Desconocido</option>
                    </select>
                  </label>

                  <label className={estilos.checkbox}>
                    <input
                      type="checkbox"
                      checked={formulario.anticipo_recibido}
                      onChange={(evento) =>
                        setFormulario((actual) => ({
                          ...actual,
                          anticipo_recibido: evento.target.checked,
                        }))
                      }
                    />
                    Anticipo recibido
                  </label>
                </div>

                <div className={estilos.accionesForm}>
                  <button
                    type="submit"
                    className={estilos.boton}
                    disabled={guardando}
                  >
                    {guardando ? "Guardando…" : "Crear apartado"}
                  </button>
                  <button
                    type="button"
                    className={estilos.botonSecundario}
                    onClick={cancelarFormulario}
                  >
                    Cancelar
                  </button>
                </div>
              </form>
            )}

            {cargando && <p className={estilos.vacio}>Cargando prendas…</p>}

            {!cargando && prendasFiltradas.length === 0 && (
              <p className={estilos.vacio}>
                No hay prendas que coincidan con la búsqueda.
              </p>
            )}

            <ul className={estilos.listaTarjetas}>
              {prendasFiltradas.map((prenda) => (
                <li key={prenda.id} className={estilos.tarjeta}>
                  <div className={estilos.tarjetaCabecera}>
                    <div>
                      <p className={estilos.codigo}>{prenda.codigo}</p>
                      <h3 className={estilos.nombre}>{prenda.nombre}</h3>
                    </div>
                    <span
                      className={`${estilos.badge} ${claseBadge(prenda.estado)}`}
                    >
                      {etiquetaEstado(prenda.estado)}
                    </span>
                  </div>

                  <p className={estilos.precio}>
                    C$ {prenda.precio.toLocaleString("es-NI")}
                  </p>

                  <dl className={estilos.detalles}>
                    <div>
                      <dt>Talla</dt>
                      <dd>{prenda.talla}</dd>
                    </div>
                    <div>
                      <dt>Categoría</dt>
                      <dd>{etiquetaCategoria(prenda.categoria)}</dd>
                    </div>
                    <div>
                      <dt>Para</dt>
                      <dd>{etiquetaSexo(prenda.sexo)}</dd>
                    </div>
                  </dl>

                  {prenda.apartado && (
                    <p className={estilos.apartadoInfo}>
                      Apartada a {prenda.apartado.nombre_cliente} ·{" "}
                      {prenda.apartado.telefono}
                      <br />
                      Hasta {formatearFechaHora(prenda.apartado.vence_en)} ·{" "}
                      {etiquetaEstado(prenda.apartado.estado)}
                      {prenda.apartado.anticipo_recibido
                        ? " · Anticipo recibido"
                        : ""}
                    </p>
                  )}

                  <div className={estilos.acciones}>
                    {prenda.estado === "disponible" && (
                      <>
                        <button
                          type="button"
                          className={estilos.boton}
                          onClick={() => abrirFormulario(prenda)}
                        >
                          Apartar
                        </button>
                        <button
                          type="button"
                          className={estilos.botonSecundario}
                          disabled={guardando}
                          onClick={() => vender(prenda)}
                        >
                          Vender
                        </button>
                      </>
                    )}
                    {prenda.estado === "apartada" && (
                      <>
                        <button
                          type="button"
                          className={estilos.boton}
                          disabled={guardando}
                          onClick={() => vender(prenda)}
                        >
                          Registrar venta
                        </button>
                        <button
                          type="button"
                          className={estilos.botonSecundario}
                          onClick={() => setVista("apartados")}
                        >
                          Ver apartados
                        </button>
                      </>
                    )}
                  </div>
                </li>
              ))}
            </ul>
          </section>
        )}

        {vista === "apartados" && (
          <section
            className={estilos.seccion}
            aria-labelledby="apartados-titulo"
          >
            <div className={estilos.seccionCabecera}>
              <h2 id="apartados-titulo" className={estilos.seccionTitulo}>
                Apartados activos
              </h2>
              <p className={estilos.contador}>{apartados.length}</p>
            </div>

            {cargando && <p className={estilos.vacio}>Cargando apartados…</p>}

            {!cargando && apartados.length === 0 && (
              <p className={estilos.vacio}>No hay apartados activos.</p>
            )}

            <ul className={estilos.listaTarjetas}>
              {apartados.map((apartado) => (
                <li key={apartado.id} className={estilos.tarjeta}>
                  <div className={estilos.tarjetaCabecera}>
                    <div>
                      <p className={estilos.codigo}>{apartado.prenda_codigo}</p>
                      <h3 className={estilos.nombre}>
                        {apartado.prenda_nombre}
                      </h3>
                    </div>
                    <span
                      className={`${estilos.badge} ${estilos.badgeApartada}`}
                    >
                      {etiquetaEstado(apartado.estado)}
                    </span>
                  </div>

                  <dl className={estilos.detalles}>
                    <div>
                      <dt>Cliente</dt>
                      <dd>{apartado.nombre_cliente}</dd>
                    </div>
                    <div>
                      <dt>Teléfono</dt>
                      <dd>{apartado.telefono}</dd>
                    </div>
                    <div>
                      <dt>Vence</dt>
                      <dd>{formatearFechaHora(apartado.vence_en)}</dd>
                    </div>
                    <div>
                      <dt>Extensiones</dt>
                      <dd>{apartado.extensiones}</dd>
                    </div>
                    <div>
                      <dt>Anticipo</dt>
                      <dd>
                        {apartado.anticipo_recibido ? "Recibido" : "No recibido"}
                      </dd>
                    </div>
                    <div>
                      <dt>Origen</dt>
                      <dd>{etiquetaOrigen(apartado.origen)}</dd>
                    </div>
                  </dl>

                  <div className={estilos.acciones}>
                    <button
                      type="button"
                      className={estilos.boton}
                      disabled={guardando}
                      onClick={() => venderApartado(apartado)}
                    >
                      Registrar venta
                    </button>
                    <button
                      type="button"
                      className={estilos.botonSecundario}
                      disabled={guardando}
                      onClick={() => extender(apartado)}
                    >
                      Extender plazo
                    </button>
                    {!apartado.anticipo_recibido && (
                      <button
                        type="button"
                        className={estilos.boton}
                        disabled={guardando}
                        onClick={() => anticipo(apartado)}
                      >
                        Marcar anticipo
                      </button>
                    )}
                    <button
                      type="button"
                      className={estilos.botonPeligro}
                      disabled={guardando}
                      onClick={() => cerrar(apartado, "no_llego")}
                    >
                      No llegó
                    </button>
                    <button
                      type="button"
                      className={estilos.botonPeligro}
                      disabled={guardando}
                      onClick={() => cerrar(apartado, "cancelada")}
                    >
                      Cancelar
                    </button>
                  </div>
                </li>
              ))}
            </ul>
          </section>
        )}

        {vista === "clientes" && (
          <section className={estilos.seccion} aria-labelledby="clientes-titulo">
            <div className={estilos.seccionCabecera}>
              <h2 id="clientes-titulo" className={estilos.seccionTitulo}>
                Clientes
              </h2>
            </div>

            <form
              className={estilos.formularioBuscador}
              onSubmit={consultarCliente}
            >
              <label className={estilos.campo}>
                <span>Teléfono del cliente</span>
                <input
                  type="tel"
                  inputMode="tel"
                  autoComplete="tel"
                  placeholder="8635 2230"
                  value={telefonoCliente}
                  onChange={(evento) =>
                    setTelefonoCliente(evento.target.value)
                  }
                />
              </label>
              <button
                type="submit"
                className={estilos.boton}
                disabled={guardando}
              >
                Buscar
              </button>
            </form>

            {clienteError && (
              <p className={estilos.error} role="alert">
                {clienteError}
              </p>
            )}

            {historial && (
              <div className={estilos.clienteResultado}>
                <div className={estilos.clienteCabecera}>
                  <div>
                    <h3 className={estilos.clienteNombre}>
                      {historial.nombre_ultimo}
                    </h3>
                    <p className={estilos.clienteTelefono}>
                      {historial.telefono}
                    </p>
                  </div>
                  <span
                    className={`${estilos.badge} ${
                      historial.requiere_anticipo
                        ? estilos.badgeApartada
                        : estilos.badgeDisponible
                    }`}
                  >
                    {historial.requiere_anticipo
                      ? "Requiere anticipo"
                      : "Sin anticipo"}
                  </span>
                </div>

                {historial.alerta && (
                  <p className={estilos.alerta} role="alert">
                    {historial.alerta}
                  </p>
                )}

                <dl className={estilos.metricas}>
                  <div className={estilos.metrica}>
                    <dt>Apartados</dt>
                    <dd>{historial.total_apartados}</dd>
                  </div>
                  <div className={estilos.metrica}>
                    <dt>Recogidos</dt>
                    <dd>{historial.recogidos}</dd>
                  </div>
                  <div className={estilos.metrica}>
                    <dt>Vencidos</dt>
                    <dd>{historial.vencidos}</dd>
                  </div>
                  <div className={estilos.metrica}>
                    <dt>No llegaron</dt>
                    <dd>{historial.no_llegaron}</dd>
                  </div>
                </dl>

                <label className={estilos.checkbox}>
                  <input
                    type="checkbox"
                    checked={requiereAnticipo}
                    onChange={(evento) =>
                      setRequiereAnticipo(evento.target.checked)
                    }
                  />
                  Requiere anticipo en el próximo apartado
                </label>

                <label className={estilos.campo}>
                  <span>Notas internas</span>
                  <textarea
                    value={notas}
                    maxLength={2000}
                    onChange={(evento) => setNotas(evento.target.value)}
                  />
                </label>

                <div className={estilos.accionesForm}>
                  <button
                    type="button"
                    className={estilos.boton}
                    disabled={guardando}
                    onClick={guardarFichaCliente}
                  >
                    Guardar ficha
                  </button>
                  <button
                    type="button"
                    className={estilos.botonPeligro}
                    disabled={guardando}
                    onClick={eliminarHistorialCliente}
                  >
                    Borrar historial
                  </button>
                </div>

                <h4 className={estilos.formularioTitulo}>Apartados</h4>
                {historial.apartados.length === 0 ? (
                  <p className={estilos.vacio}>Sin apartados registrados.</p>
                ) : (
                  <ul className={estilos.historial}>
                    {historial.apartados.map((apartado) => (
                      <li
                        key={apartado.id}
                        className={estilos.historialItem}
                      >
                        <strong>
                          {apartado.prenda_codigo} · {apartado.prenda_nombre}
                        </strong>
                        <p>
                          {etiquetaEstado(apartado.estado)} · Vence{" "}
                          {formatearFechaHora(apartado.vence_en)}
                          {apartado.anticipo_recibido
                            ? " · Anticipo recibido"
                            : ""}
                        </p>
                      </li>
                    ))}
                  </ul>
                )}
              </div>
            )}
          </section>
        )}

        {vista === "ventas" && <VentasPanel />}
        {vista === "dashboard" && <DashboardPanel />}
        {vista === "calendario" && <CalendarioPanel />}
        {vista === "configuracion" && <ConfiguracionPanel />}
      </main>
    </div>
  );
}
