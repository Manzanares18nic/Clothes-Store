import {
  useEffect,
  useMemo,
  useRef,
  useState,
  type FormEvent,
} from "react";
import { Navigate, useNavigate } from "react-router-dom";

import type {
  ApartadoAdmin,
  ClienteLista,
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
  crearCategoria,
  crearCliente,
  crearApartado,
  eliminarCategoria,
  eliminarPrenda,
  listarCategorias,
  listarClientes,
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
import { MensajeTemporal } from "./MensajeTemporal";
import { PrendaNuevaForm } from "./PrendaNuevaForm";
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

type FiltroEstadoPrenda = "todos" | "disponible" | "apartada" | "vendida";

interface FormApartado {
  nombre: string;
  telefono: string;
  origen: OrigenApartado;
  anticipo_recibido: boolean;
}

interface FormCliente {
  nombre: string;
  telefono: string;
}

const FORMULARIO_INICIAL: FormApartado = {
  nombre: "",
  telefono: "",
  origen: "wa",
  anticipo_recibido: false,
};

const CLIENTE_INICIAL: FormCliente = { nombre: "", telefono: "" };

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
  const [categorias, setCategorias] = useState<string[]>([]);
  const [clientes, setClientes] = useState<ClienteLista[]>([]);
  const [sugerenciasClientes, setSugerenciasClientes] = useState<ClienteLista[]>(
    []
  );
  const [clienteSeleccionadoId, setClienteSeleccionadoId] = useState<
    string | null
  >(null);
  const [cargando, setCargando] = useState(false);
  const [guardando, setGuardando] = useState(false);
  const [error, setError] = useState("");
  const [mensaje, setMensaje] = useState("");
  const [mostrarFormularioPrenda, setMostrarFormularioPrenda] = useState(false);
  const [mostrarFormularioCliente, setMostrarFormularioCliente] =
    useState(false);
  const [prendaEditando, setPrendaEditando] = useState<PrendaAdmin | null>(null);
  const modalEdicionRef = useRef<HTMLDialogElement>(null);
  const modalApartadoRef = useRef<HTMLDialogElement>(null);

  const [busqueda, setBusqueda] = useState("");
  const [filtroEstadoPrenda, setFiltroEstadoPrenda] =
    useState<FiltroEstadoPrenda>("todos");
  const [busquedaApartado, setBusquedaApartado] = useState("");
  const [busquedaCliente, setBusquedaCliente] = useState("");
  const [nombreCategoria, setNombreCategoria] = useState("");
  const [seleccionada, setSeleccionada] = useState<PrendaAdmin | null>(null);
  const [formulario, setFormulario] =
    useState<FormApartado>(FORMULARIO_INICIAL);
  const [errorApartado, setErrorApartado] = useState("");
  const [formularioCliente, setFormularioCliente] =
    useState<FormCliente>(CLIENTE_INICIAL);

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
      const [prendasApi, apartadosApi, categoriasApi, clientesApi] =
        await Promise.all([
          buscarPrendas(),
          listarApartados(),
          listarCategorias(),
          listarClientes(),
        ]);
      setPrendas(prendasApi);
      setApartados(apartadosApi);
      setCategorias(categoriasApi);
      setClientes(clientesApi);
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

  useEffect(() => {
    if (!seleccionada || clienteSeleccionadoId) {
      setSugerenciasClientes([]);
      return;
    }

    const nombre = formulario.nombre.trim();
    const consulta =
      nombre.length >= 2
        ? nombre
        : formulario.telefono.length >= 3
          ? formulario.telefono
          : "";
    if (!consulta) {
      setSugerenciasClientes([]);
      return;
    }

    setSugerenciasClientes([]);
    setErrorApartado("");
    let vigente = true;
    const temporizador = window.setTimeout(() => {
      listarClientes(consulta)
        .then((resultados) => {
          if (vigente) setSugerenciasClientes(resultados);
        })
        .catch((fallo: unknown) => {
          if (vigente) setErrorApartado(mensajeDeError(fallo));
        });
    }, 250);
    return () => {
      vigente = false;
      window.clearTimeout(temporizador);
    };
  }, [
    clienteSeleccionadoId,
    formulario.nombre,
    formulario.telefono,
    seleccionada,
  ]);

  useEffect(() => {
    const dialogo = modalEdicionRef.current;
    if (!prendaEditando || !dialogo) return;
    dialogo.showModal();
    return () => {
      if (dialogo.open) dialogo.close();
    };
  }, [prendaEditando]);

  useEffect(() => {
    const dialogo = modalApartadoRef.current;
    if (!seleccionada || !dialogo) return;
    dialogo.showModal();
    return () => {
      if (dialogo.open) dialogo.close();
    };
  }, [seleccionada]);

  const prendasFiltradas = useMemo(() => {
    const texto = normalizarTexto(busqueda);
    const ordenEstado: Record<string, number> = {
      disponible: 0,
      apartada: 1,
      vendida: 2,
    };
    return prendas
      .filter((prenda) => {
        const coincideEstado =
          filtroEstadoPrenda === "todos" ||
          prenda.estado === filtroEstadoPrenda;
        const coincideTexto =
          !texto ||
          normalizarTexto(prenda.codigo).includes(texto) ||
          normalizarTexto(prenda.nombre).includes(texto);
        return coincideEstado && coincideTexto;
      })
      .sort(
        (a, b) =>
          (ordenEstado[a.estado] ?? 3) - (ordenEstado[b.estado] ?? 3) ||
          a.codigo.localeCompare(b.codigo, "es")
      );
  }, [prendas, busqueda, filtroEstadoPrenda]);

  const apartadosFiltrados = useMemo(() => {
    const texto = normalizarTexto(busquedaApartado);
    if (!texto) return apartados;
    return apartados.filter(
      (apartado) =>
        normalizarTexto(apartado.nombre_cliente).includes(texto) ||
        normalizarTexto(apartado.telefono).includes(texto) ||
        normalizarTexto(apartado.prenda_codigo).includes(texto) ||
        normalizarTexto(apartado.prenda_nombre).includes(texto)
    );
  }, [apartados, busquedaApartado]);

  function abrirFormulario(prenda: PrendaAdmin) {
    setSeleccionada(prenda);
    setFormulario(FORMULARIO_INICIAL);
    setErrorApartado("");
    setError("");
    setMensaje("");
  }

  function cancelarFormulario() {
    setSeleccionada(null);
    setFormulario(FORMULARIO_INICIAL);
    setErrorApartado("");
    setSugerenciasClientes([]);
    setClienteSeleccionadoId(null);
  }

  function prendaGuardada(prenda: PrendaAdmin) {
    setMostrarFormularioPrenda(false);
    setPrendaEditando(null);
    setMensaje(`Prenda ${prenda.codigo} guardada en el catálogo.`);
    void cargarDatos();
  }

  async function guardarCategoria(evento: FormEvent) {
    evento.preventDefault();
    setGuardando(true);
    setError("");
    setMensaje("");
    try {
      const nueva = await crearCategoria(nombreCategoria.trim());
      setCategorias((actuales) =>
        [...actuales, nueva.nombre].sort((a, b) => a.localeCompare(b, "es"))
      );
      setNombreCategoria("");
      setMensaje(`Categoría ${nueva.nombre} creada.`);
    } catch (fallo) {
      setError(mensajeDeError(fallo));
    } finally {
      setGuardando(false);
    }
  }

  async function borrarCategoria(nombre: string) {
    if (!window.confirm(`¿Eliminar la categoría ${nombre}?`)) return;
    setGuardando(true);
    setError("");
    setMensaje("");
    try {
      await eliminarCategoria(nombre);
      setCategorias((actuales) => actuales.filter((item) => item !== nombre));
      setMensaje(`Categoría ${nombre} eliminada.`);
    } catch (fallo) {
      setError(mensajeDeError(fallo));
    } finally {
      setGuardando(false);
    }
  }

  function borrarPrenda(prenda: PrendaAdmin) {
    if (
      !window.confirm(
        `¿Eliminar ${prenda.codigo}? Solo se puede eliminar si no tiene ventas ni apartados.`
      )
    ) {
      return;
    }
    void ejecutarAccion(
      () => eliminarPrenda(prenda.id),
      `Prenda ${prenda.codigo} eliminada.`
    );
  }

  async function crear(evento: FormEvent) {
    evento.preventDefault();
    if (!seleccionada) return;

    setGuardando(true);
    setError("");
    setErrorApartado("");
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
      setErrorApartado(mensajeDeError(fallo));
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

  async function consultarCliente(telefono: string) {
    setClienteError("");
    setHistorial(null);
    setGuardando(true);
    try {
      const datos = await buscarCliente(telefono);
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

  async function buscarClientesEnLista(evento: FormEvent) {
    evento.preventDefault();
    setGuardando(true);
    setClienteError("");
    try {
      setClientes(await listarClientes(busquedaCliente));
    } catch (fallo) {
      setClienteError(mensajeDeError(fallo));
    } finally {
      setGuardando(false);
    }
  }

  async function guardarCliente(evento: FormEvent) {
    evento.preventDefault();
    setGuardando(true);
    setError("");
    setMensaje("");
    try {
      const creado = await crearCliente({
        nombre: formularioCliente.nombre.trim(),
        telefono: formularioCliente.telefono,
      });
      setClientes((actuales) =>
        [...actuales.filter((cliente) => cliente.id !== creado.id), creado].sort(
          (a, b) => a.nombre_ultimo.localeCompare(b.nombre_ultimo, "es")
        )
      );
      setFormularioCliente(CLIENTE_INICIAL);
      setMostrarFormularioCliente(false);
      setMensaje(`Cliente ${creado.nombre_ultimo} registrado.`);
    } catch (fallo) {
      setError(mensajeDeError(fallo));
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
        <img
          className={estilos.logoPanel}
          src="/logo.png"
          alt="Cyber Villa Holanda"
        />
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
          <MensajeTemporal mensaje={mensaje} alCerrar={() => setMensaje("")} />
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
              <button
                type="button"
                className={estilos.boton}
                onClick={() => setMostrarFormularioPrenda((mostrar) => !mostrar)}
              >
                {mostrarFormularioPrenda ? "Cerrar" : "Agregar prenda"}
              </button>
            </div>

            {mostrarFormularioPrenda && (
              <PrendaNuevaForm
                alCrear={prendaGuardada}
                alCancelar={() => setMostrarFormularioPrenda(false)}
                categorias={categorias}
              />
            )}

            <details className={estilos.bloque}>
              <summary className={estilos.formularioTitulo}>
                Gestionar categorías
              </summary>
              <form
                className={estilos.formularioBuscador}
                onSubmit={guardarCategoria}
              >
                <label className={estilos.campo}>
                  <span>Agregar categoría</span>
                  <input
                    value={nombreCategoria}
                    maxLength={40}
                    required
                    onChange={(evento) =>
                      setNombreCategoria(evento.target.value)
                    }
                  />
                </label>
                <button
                  type="submit"
                  className={estilos.boton}
                  disabled={guardando}
                >
                  Agregar
                </button>
              </form>
              <ul className={estilos.listaSimple}>
                {categorias.map((categoria) => (
                  <li key={categoria} className={estilos.filaLista}>
                    <span>{etiquetaCategoria(categoria)}</span>
                    <button
                      type="button"
                      className={estilos.botonPeligro}
                      disabled={guardando}
                      onClick={() => void borrarCategoria(categoria)}
                    >
                      Eliminar
                    </button>
                  </li>
                ))}
              </ul>
            </details>

            <div className={estilos.formularioBuscador}>
              <label className={estilos.campo}>
                <span>Buscar por código o nombre</span>
                <input
                  type="search"
                  value={busqueda}
                  onChange={(evento) => setBusqueda(evento.target.value)}
                  placeholder="CVH-0123 o camisa"
                />
              </label>
              <label className={estilos.campo}>
                <span>Filtrar por estado</span>
                <select
                  value={filtroEstadoPrenda}
                  onChange={(evento) =>
                    setFiltroEstadoPrenda(
                      evento.target.value as FiltroEstadoPrenda
                    )
                  }
                >
                  <option value="todos">Todos los estados</option>
                  <option value="disponible">Disponible</option>
                  <option value="apartada">Apartada</option>
                  <option value="vendida">Vendida</option>
                </select>
              </label>
            </div>

            {cargando && <p className={estilos.vacio}>Cargando prendas…</p>}

            {!cargando && prendasFiltradas.length === 0 && (
              <p className={estilos.vacio}>
                No hay prendas que coincidan con la búsqueda.
              </p>
            )}

            <ul className={estilos.listaTarjetas}>
              {prendasFiltradas.map((prenda) => (
                <li key={prenda.id} className={estilos.tarjeta}>
                  {prenda.foto_url && (
                    <img
                      className={estilos.fotoPrendaAdmin}
                      src={prenda.foto_url}
                      alt={`Foto de ${prenda.nombre}`}
                      loading="lazy"
                    />
                  )}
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
                    <button
                      type="button"
                      className={estilos.botonSecundario}
                      disabled={prenda.estado === "vendida"}
                      title={
                        prenda.estado === "vendida"
                          ? "No se puede editar una prenda vendida."
                          : undefined
                      }
                      onClick={() => setPrendaEditando(prenda)}
                    >
                      Editar
                    </button>
                    <button
                      type="button"
                      className={estilos.botonPeligro}
                      disabled={guardando}
                      onClick={() => borrarPrenda(prenda)}
                    >
                      Eliminar
                    </button>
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
              <p className={estilos.contador}>
                {busquedaApartado.trim()
                  ? `${apartadosFiltrados.length} de ${apartados.length}`
                  : apartados.length}
              </p>
            </div>

            <label className={estilos.campo}>
              <span>Buscar por cliente, teléfono o prenda</span>
              <input
                type="search"
                value={busquedaApartado}
                onChange={(evento) => setBusquedaApartado(evento.target.value)}
                placeholder="Nombre, teléfono o código"
              />
            </label>

            {cargando && <p className={estilos.vacio}>Cargando apartados…</p>}

            {!cargando && apartados.length === 0 && (
              <p className={estilos.vacio}>No hay apartados activos.</p>
            )}

            {!cargando &&
              apartados.length > 0 &&
              apartadosFiltrados.length === 0 && (
                <p className={estilos.vacio}>
                  No encontramos apartados para esa búsqueda.
                </p>
              )}

            <ul className={estilos.listaTarjetas}>
              {apartadosFiltrados.map((apartado) => (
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
              <button
                type="button"
                className={estilos.boton}
                onClick={() =>
                  setMostrarFormularioCliente((mostrar) => !mostrar)
                }
              >
                {mostrarFormularioCliente ? "Cancelar" : "Agregar cliente"}
              </button>
            </div>

            {mostrarFormularioCliente && (
              <form className={estilos.formulario} onSubmit={guardarCliente}>
                <h3 className={estilos.formularioTitulo}>Nuevo cliente</h3>
                <div className={estilos.formularioGrid}>
                  <label className={estilos.campo}>
                    <span>Nombre</span>
                    <input
                      required
                      maxLength={120}
                      pattern="[^0-9]*"
                      value={formularioCliente.nombre}
                      onChange={(evento) =>
                        setFormularioCliente((actual) => ({
                          ...actual,
                          nombre: evento.target.value.replace(/[0-9]/g, ""),
                        }))
                      }
                    />
                  </label>
                  <label className={estilos.campo}>
                    <span>Teléfono (8 dígitos)</span>
                    <input
                      type="tel"
                      inputMode="numeric"
                      required
                      pattern="[0-9]{8}"
                      maxLength={8}
                      value={formularioCliente.telefono}
                      onChange={(evento) =>
                        setFormularioCliente((actual) => ({
                          ...actual,
                          telefono: evento.target.value
                            .replace(/[^0-9]/g, "")
                            .slice(0, 8),
                        }))
                      }
                    />
                  </label>
                </div>
                <div className={estilos.accionesForm}>
                  <button
                    type="submit"
                    className={estilos.boton}
                    disabled={guardando}
                  >
                    {guardando ? "Guardando…" : "Guardar cliente"}
                  </button>
                </div>
              </form>
            )}

            <form
              className={estilos.formularioBuscador}
              onSubmit={buscarClientesEnLista}
            >
              <label className={estilos.campo}>
                <span>Buscar por nombre o teléfono</span>
                <input
                  type="search"
                  value={busquedaCliente}
                  onChange={(evento) => setBusquedaCliente(evento.target.value)}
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

            {clientes.length === 0 ? (
              <p className={estilos.vacio}>No hay clientes registrados.</p>
            ) : (
              <ul className={estilos.listaSimple}>
                {clientes.map((cliente) => (
                  <li key={cliente.id} className={estilos.filaLista}>
                    <div>
                      <strong>{cliente.nombre_ultimo}</strong>
                      <p>{cliente.telefono}</p>
                    </div>
                    <button
                      type="button"
                      className={estilos.botonSecundario}
                      disabled={guardando}
                      onClick={() => void consultarCliente(cliente.telefono)}
                    >
                      Ver ficha
                    </button>
                  </li>
                ))}
              </ul>
            )}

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
                  <div className={estilos.clienteCabeceraAcciones}>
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
                    <button
                      type="button"
                      className={estilos.botonCerrarFicha}
                      aria-label="Cerrar ficha del cliente"
                      onClick={() => {
                        setHistorial(null);
                        setClienteError("");
                      }}
                    >
                      ×
                    </button>
                  </div>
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

        {seleccionada && (
          <dialog
            ref={modalApartadoRef}
            className={estilos.modalOverlay}
            aria-labelledby="nuevo-apartado-titulo"
            onCancel={(evento) => {
              evento.preventDefault();
              cancelarFormulario();
            }}
            onClick={(evento) => {
              if (evento.target === evento.currentTarget) {
                cancelarFormulario();
              }
            }}
          >
            <div className={estilos.modalContenido}>
              <button
                type="button"
                className={estilos.botonCerrarModal}
                aria-label="Cerrar formulario de apartado"
                onClick={cancelarFormulario}
              >
                ×
              </button>
              <form className={estilos.formulario} onSubmit={crear}>
                <h3
                  id="nuevo-apartado-titulo"
                  className={estilos.formularioTitulo}
                >
                  Nuevo apartado para {seleccionada.codigo}
                </h3>
                <div className={estilos.formularioGrid}>
                  <label className={estilos.campo}>
                    <span>Nombre del cliente</span>
                    <input
                      type="text"
                      required
                      maxLength={120}
                      pattern="[^0-9]*"
                      value={formulario.nombre}
                      onChange={(evento) => {
                        setClienteSeleccionadoId(null);
                        setFormulario((actual) => ({
                          ...actual,
                          nombre: evento.target.value.replace(/[0-9]/g, ""),
                        }));
                      }}
                    />
                  </label>

                  <label className={estilos.campo}>
                    <span>Teléfono (8 dígitos)</span>
                    <input
                      type="tel"
                      inputMode="numeric"
                      autoComplete="tel"
                      required
                      pattern="[0-9]{8}"
                      maxLength={8}
                      placeholder="86352230"
                      value={formulario.telefono}
                      onChange={(evento) => {
                        setClienteSeleccionadoId(null);
                        setFormulario((actual) => ({
                          ...actual,
                          telefono: evento.target.value
                            .replace(/[^0-9]/g, "")
                            .slice(0, 8),
                        }));
                      }}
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

                {sugerenciasClientes.length > 0 && (
                  <ul
                    className={estilos.sugerenciasClientes}
                    aria-label="Clientes encontrados"
                  >
                    {sugerenciasClientes.map((cliente) => (
                      <li key={cliente.id}>
                        <button
                          type="button"
                          className={estilos.botonSugerencia}
                          onClick={() => {
                            setFormulario((actual) => ({
                              ...actual,
                              nombre: cliente.nombre_ultimo,
                              telefono: cliente.telefono,
                            }));
                            setClienteSeleccionadoId(cliente.id);
                            setSugerenciasClientes([]);
                          }}
                        >
                          <strong>{cliente.nombre_ultimo}</strong>
                          <span>{cliente.telefono}</span>
                        </button>
                      </li>
                    ))}
                  </ul>
                )}

                {errorApartado && (
                  <p className={estilos.error} role="alert">
                    {errorApartado}
                  </p>
                )}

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
            </div>
          </dialog>
        )}

        {prendaEditando && (
          <dialog
            ref={modalEdicionRef}
            className={estilos.modalOverlay}
            aria-labelledby="editar-prenda-titulo"
            onCancel={(evento) => {
              evento.preventDefault();
              setPrendaEditando(null);
            }}
            onClick={(evento) => {
              if (evento.target === evento.currentTarget) {
                setPrendaEditando(null);
              }
            }}
          >
            <div className={estilos.modalContenido}>
              <button
                type="button"
                className={estilos.botonCerrarModal}
                aria-label="Cerrar edición"
                onClick={() => setPrendaEditando(null)}
              >
                ×
              </button>
              <PrendaNuevaForm
                prenda={prendaEditando}
                alCrear={prendaGuardada}
                alCancelar={() => setPrendaEditando(null)}
                categorias={categorias}
              />
            </div>
          </dialog>
        )}
      </main>
    </div>
  );
}
