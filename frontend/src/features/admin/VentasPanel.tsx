import { useEffect, useMemo, useState, type FormEvent } from "react";

import type { VentaAdmin } from "../../lib/adminApi";
import { anularVenta, listarVentas } from "../../lib/adminApi";
import {
  fechaLocalISO,
  formatearCordobas,
  formatearFechaHora,
  primerDiaMesISO,
} from "../../lib/fechas";
import { mensajeDeError } from "../../lib/http";
import estilos from "./panel.module.css";

export function VentasPanel() {
  const [desde, setDesde] = useState(primerDiaMesISO());
  const [hasta, setHasta] = useState(fechaLocalISO());
  const [incluirAnuladas, setIncluirAnuladas] = useState(true);
  const [ventas, setVentas] = useState<VentaAdmin[]>([]);
  const [cargando, setCargando] = useState(true);
  const [guardando, setGuardando] = useState(false);
  const [error, setError] = useState("");
  const [mensaje, setMensaje] = useState("");

  async function cargar() {
    setCargando(true);
    setError("");
    try {
      setVentas(
        await listarVentas({ desde, hasta, incluirAnuladas })
      );
    } catch (fallo) {
      setError(mensajeDeError(fallo));
    } finally {
      setCargando(false);
    }
  }

  useEffect(() => {
    void cargar();
    // La primera carga usa el mes actual; los filtros se aplican con el botón.
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  const resumen = useMemo(() => {
    const activas = ventas.filter((venta) => !venta.anulada);
    return {
      total: activas.reduce((suma, venta) => suma + venta.monto, 0),
      cantidad: activas.length,
      anuladas: ventas.length - activas.length,
    };
  }, [ventas]);

  function filtrar(evento: FormEvent) {
    evento.preventDefault();
    setMensaje("");
    void cargar();
  }

  async function anular(venta: VentaAdmin) {
    const motivo = window.prompt(
      `Motivo de la anulación de ${venta.prenda_codigo}:`
    );
    if (!motivo || !motivo.trim()) return;

    setGuardando(true);
    setError("");
    setMensaje("");
    try {
      await anularVenta(venta.id, motivo.trim());
      setMensaje(
        `Venta de ${venta.prenda_codigo} anulada. La prenda vuelve a estar disponible.`
      );
      await cargar();
    } catch (fallo) {
      setError(mensajeDeError(fallo));
    } finally {
      setGuardando(false);
    }
  }

  return (
    <section className={estilos.seccion} aria-labelledby="ventas-titulo">
      <div className={estilos.seccionCabecera}>
        <h2 id="ventas-titulo" className={estilos.seccionTitulo}>
          Ventas
        </h2>
        <p className={estilos.contador}>
          {resumen.cantidad} activas · {resumen.anuladas} anuladas
        </p>
      </div>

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

      <form className={estilos.formulario} onSubmit={filtrar}>
        <div className={estilos.formularioGrid}>
          <label className={estilos.campo}>
            <span>Desde</span>
            <input
              type="date"
              value={desde}
              onChange={(evento) => setDesde(evento.target.value)}
            />
          </label>
          <label className={estilos.campo}>
            <span>Hasta</span>
            <input
              type="date"
              value={hasta}
              onChange={(evento) => setHasta(evento.target.value)}
            />
          </label>
          <label className={estilos.checkbox}>
            <input
              type="checkbox"
              checked={incluirAnuladas}
              onChange={(evento) => setIncluirAnuladas(evento.target.checked)}
            />
            Incluir anuladas
          </label>
          <button
            type="submit"
            className={estilos.boton}
            disabled={cargando || guardando}
          >
            Filtrar
          </button>
        </div>
      </form>

      <dl className={estilos.metricas}>
        <div className={estilos.metrica}>
          <dt>Total vendido</dt>
          <dd>{formatearCordobas(resumen.total)}</dd>
        </div>
        <div className={estilos.metrica}>
          <dt>Ventas activas</dt>
          <dd>{resumen.cantidad}</dd>
        </div>
        <div className={estilos.metrica}>
          <dt>Anuladas</dt>
          <dd>{resumen.anuladas}</dd>
        </div>
      </dl>

      {cargando && <p className={estilos.vacio}>Cargando ventas…</p>}
      {!cargando && ventas.length === 0 && (
        <p className={estilos.vacio}>No hay ventas en el periodo elegido.</p>
      )}

      <ul className={estilos.listaTarjetas}>
        {ventas.map((venta) => (
          <li key={venta.id} className={estilos.tarjeta}>
            <div className={estilos.tarjetaCabecera}>
              <div>
                <p className={estilos.codigo}>{venta.prenda_codigo}</p>
                <h3 className={estilos.nombre}>{venta.prenda_nombre}</h3>
              </div>
              <span
                className={`${estilos.badge} ${
                  venta.anulada ? estilos.badgeVendida : estilos.badgeDisponible
                }`}
              >
                {venta.anulada ? "Anulada" : "Vendida"}
              </span>
            </div>

            <p className={estilos.precio}>{formatearCordobas(venta.monto)}</p>

            <dl className={estilos.detalles}>
              <div>
                <dt>Fecha</dt>
                <dd>{formatearFechaHora(venta.fecha_hora)}</dd>
              </div>
              <div>
                <dt>Talla</dt>
                <dd>{venta.prenda_talla}</dd>
              </div>
              {venta.cliente_nombre && (
                <div>
                  <dt>Cliente del apartado</dt>
                  <dd>{venta.cliente_nombre}</dd>
                </div>
              )}
            </dl>

            {venta.anulada && venta.anulada_motivo && (
              <p className={estilos.apartadoInfo}>
                Motivo: {venta.anulada_motivo}
              </p>
            )}

            {!venta.anulada && (
              <div className={estilos.acciones}>
                <button
                  type="button"
                  className={estilos.botonPeligro}
                  disabled={guardando}
                  onClick={() => anular(venta)}
                >
                  Anular devolución
                </button>
              </div>
            )}
          </li>
        ))}
      </ul>
    </section>
  );
}
