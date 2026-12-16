import { useEffect, useMemo, useState } from "react";

import type { VentaAdmin } from "../../lib/adminApi";
import { anularVenta, listarVentas } from "../../lib/adminApi";
import {
  fechaLocalISO,
  formatearCordobas,
  formatearFechaHora,
} from "../../lib/fechas";
import { mensajeDeError } from "../../lib/http";
import { MensajeTemporal } from "./MensajeTemporal";
import estilos from "./panel.module.css";

export function VentasPanel() {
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
        await listarVentas({
          desde: fechaLocalISO(),
          hasta: fechaLocalISO(),
          incluirAnuladas,
        })
      );
    } catch (fallo) {
      setError(mensajeDeError(fallo));
    } finally {
      setCargando(false);
    }
  }

  useEffect(() => {
    void cargar();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [incluirAnuladas]);

  const resumen = useMemo(() => {
    const activas = ventas.filter((venta) => !venta.anulada);
    return {
      total: activas.reduce((suma, venta) => suma + venta.monto, 0),
      cantidad: activas.length,
      anuladas: ventas.length - activas.length,
    };
  }, [ventas]);

  async function anular(venta: VentaAdmin) {
    const motivo = window.prompt(
      venta.anticipo_pendiente
        ? `Motivo para devolver el anticipo de ${venta.prenda_codigo}:`
        : `Motivo de la anulación de ${venta.prenda_codigo}:`
    );
    if (!motivo || !motivo.trim()) return;

    setGuardando(true);
    setError("");
    setMensaje("");
    try {
      await anularVenta(venta.id, motivo.trim());
      setMensaje(
        venta.anticipo_pendiente
          ? `Anticipo de ${venta.prenda_codigo} anulado.`
          : `Venta de ${venta.prenda_codigo} anulada. La prenda vuelve a estar disponible.`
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
          Ventas de hoy
        </h2>
        <p className={estilos.contador}>
          {resumen.cantidad} activas · {resumen.anuladas} anuladas
        </p>
      </div>

      {mensaje && (
        <MensajeTemporal mensaje={mensaje} alCerrar={() => setMensaje("")} />
      )}
      {error && (
        <p className={estilos.error} role="alert">
          {error}
        </p>
      )}

      <label className={estilos.checkbox}>
        <input
          type="checkbox"
          checked={incluirAnuladas}
          onChange={(evento) => setIncluirAnuladas(evento.target.checked)}
        />
        Incluir anuladas
      </label>

      <dl className={estilos.metricas}>
        <div className={estilos.metrica}>
          <dt>Dinero recibido</dt>
          <dd>{formatearCordobas(resumen.total)}</dd>
        </div>
        <div className={estilos.metrica}>
          <dt>Ventas y anticipos</dt>
          <dd>{resumen.cantidad}</dd>
        </div>
        <div className={estilos.metrica}>
          <dt>Anuladas</dt>
          <dd>{resumen.anuladas}</dd>
        </div>
      </dl>

      {cargando && <p className={estilos.vacio}>Cargando ventas…</p>}
      {!cargando && ventas.length === 0 && (
        <p className={estilos.vacio}>No hay ventas registradas hoy.</p>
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
                  venta.anulada
                    ? estilos.badgeVendida
                    : venta.anticipo_pendiente
                      ? estilos.badgeApartada
                      : estilos.badgeDisponible
                }`}
              >
                {venta.anulada
                  ? "Anulada"
                  : venta.anticipo_pendiente
                    ? "Anticipo recibido"
                    : "Vendida"}
              </span>
            </div>

            <p className={estilos.precio}>
              {formatearCordobas(venta.monto)}
              {venta.anticipo_pendiente &&
                ` de ${formatearCordobas(venta.monto_total)}`}
            </p>

            <dl className={estilos.detalles}>
              <div>
                <dt>Fecha</dt>
                <dd>{formatearFechaHora(venta.fecha_hora)}</dd>
              </div>
              <div>
                <dt>Talla</dt>
                <dd>{venta.prenda_talla}</dd>
              </div>
              <div>
                <dt>Cliente</dt>
                <dd>{venta.cliente_nombre ?? "Visitante"}</dd>
              </div>
              {venta.anticipo_pendiente && (
                <div>
                  <dt>Saldo pendiente</dt>
                  <dd>
                    {formatearCordobas(venta.monto_total - venta.monto)}
                  </dd>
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
                  {venta.anticipo_pendiente
                    ? "Devolver anticipo"
                    : "Anular devolución"}
                </button>
              </div>
            )}
          </li>
        ))}
      </ul>
    </section>
  );
}
