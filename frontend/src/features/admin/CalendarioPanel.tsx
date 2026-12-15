import { useEffect, useMemo, useState } from "react";

import type {
  CalendarioMes,
  DiaCalendario,
  VentaAdmin,
} from "../../lib/adminApi";
import { listarVentas, obtenerCalendario } from "../../lib/adminApi";
import {
  fechaLocalISO,
  formatearCordobas,
  formatearFecha,
  formatearFechaHora,
  nombreMes,
} from "../../lib/fechas";
import { mensajeDeError } from "../../lib/http";
import estilos from "./panel.module.css";

const DIAS_SEMANA = ["L", "M", "M", "J", "V", "S", "D"];

function mesAnterior(anio: number, mes: number): [number, number] {
  return mes === 1 ? [anio - 1, 12] : [anio, mes - 1];
}

function mesSiguiente(anio: number, mes: number): [number, number] {
  return mes === 12 ? [anio + 1, 1] : [anio, mes + 1];
}

export function CalendarioPanel() {
  const hoy = fechaLocalISO();
  const [anio, setAnio] = useState(Number(hoy.slice(0, 4)));
  const [mes, setMes] = useState(Number(hoy.slice(5, 7)));
  const [calendario, setCalendario] = useState<CalendarioMes | null>(null);
  const [seleccionado, setSeleccionado] = useState<string | null>(null);
  const [ventasDia, setVentasDia] = useState<VentaAdmin[]>([]);
  const [cargando, setCargando] = useState(true);
  const [cargandoDia, setCargandoDia] = useState(false);
  const [error, setError] = useState("");

  async function cargar(anioNuevo = anio, mesNuevo = mes) {
    setCargando(true);
    setError("");
    setSeleccionado(null);
    setVentasDia([]);
    try {
      setCalendario(await obtenerCalendario(anioNuevo, mesNuevo));
    } catch (fallo) {
      setError(mensajeDeError(fallo));
    } finally {
      setCargando(false);
    }
  }

  useEffect(() => {
    void cargar();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  function cambiarMes(delta: -1 | 1) {
    const [nuevoAnio, nuevoMes] =
      delta === -1 ? mesAnterior(anio, mes) : mesSiguiente(anio, mes);
    setAnio(nuevoAnio);
    setMes(nuevoMes);
    void cargar(nuevoAnio, nuevoMes);
  }

  async function abrirDia(dia: DiaCalendario) {
    setSeleccionado(dia.fecha);
    setCargandoDia(true);
    setError("");
    try {
      setVentasDia(
        await listarVentas({
          desde: dia.fecha,
          hasta: dia.fecha,
          incluirAnuladas: true,
        })
      );
    } catch (fallo) {
      setError(mensajeDeError(fallo));
    } finally {
      setCargandoDia(false);
    }
  }

  const semanas = useMemo(() => {
    if (!calendario) return [];
    const [anioTexto, mesTexto] = [calendario.anio, calendario.mes];
    const primerDia = new Date(
      Date.UTC(anioTexto, mesTexto - 1, 1, 12)
    ).getUTCDay();
    const espacios = (primerDia + 6) % 7;
    const celdas: Array<DiaCalendario | null> = [
      ...Array.from({ length: espacios }, () => null),
      ...calendario.dias,
    ];
    while (celdas.length % 7 !== 0) celdas.push(null);

    const grupos: Array<Array<DiaCalendario | null>> = [];
    for (let indice = 0; indice < celdas.length; indice += 7) {
      grupos.push(celdas.slice(indice, indice + 7));
    }
    return grupos;
  }, [calendario]);

  return (
    <section className={estilos.seccion} aria-labelledby="calendario-titulo">
      <div className={estilos.seccionCabecera}>
        <h2 id="calendario-titulo" className={estilos.seccionTitulo}>
          Calendario de ventas
        </h2>
        <p className={estilos.contador}>
          {calendario
            ? `${calendario.ventas} ventas · ${formatearCordobas(
                calendario.total
              )}`
            : ""}
        </p>
      </div>

      {error && (
        <p className={estilos.error} role="alert">
          {error}
        </p>
      )}

      <div className={estilos.calendarioCabecera}>
        <button
          type="button"
          className={estilos.botonSecundario}
          onClick={() => cambiarMes(-1)}
          aria-label="Mes anterior"
        >
          ← Anterior
        </button>
        <strong className={estilos.calendarioMes}>
          {nombreMes(anio, mes)}
        </strong>
        <button
          type="button"
          className={estilos.botonSecundario}
          onClick={() => cambiarMes(1)}
          aria-label="Mes siguiente"
        >
          Siguiente →
        </button>
      </div>

      {cargando && <p className={estilos.vacio}>Cargando calendario…</p>}

      {!cargando && calendario && (
        <div className={estilos.calendario}>
          <div className={estilos.diasSemana}>
            {DIAS_SEMANA.map((dia, indice) => (
              <span key={`${dia}-${indice}`}>{dia}</span>
            ))}
          </div>
          <div className={estilos.calendarioSemanas}>
            {semanas.map((semana, indiceSemana) => (
              <div key={indiceSemana} className={estilos.semanaCalendario}>
                {semana.map((dia, indiceDia) =>
                  dia ? (
                    <button
                      key={dia.fecha}
                      type="button"
                      className={`${estilos.diaCalendario} ${
                        seleccionado === dia.fecha
                          ? estilos.diaSeleccionado
                          : ""
                      }`}
                      onClick={() => void abrirDia(dia)}
                      aria-label={`${formatearFecha(dia.fecha)}: ${formatearCordobas(
                        dia.total
                      )}`}
                    >
                      <span className={estilos.diaNumero}>
                        {Number(dia.fecha.slice(8, 10))}
                      </span>
                      <span className={estilos.diaTotal}>
                        {dia.total > 0
                          ? formatearCordobas(dia.total)
                          : "—"}
                      </span>
                    </button>
                  ) : (
                    <span
                      key={`vacio-${indiceSemana}-${indiceDia}`}
                      className={estilos.diaVacio}
                    />
                  )
                )}
              </div>
            ))}
          </div>
        </div>
      )}

      {seleccionado && (
        <section className={estilos.bloque} aria-live="polite">
          <h3 className={estilos.formularioTitulo}>
            Detalle del {formatearFecha(seleccionado)}
          </h3>
          {cargandoDia && <p className={estilos.vacio}>Cargando ventas…</p>}
          {!cargandoDia && ventasDia.length === 0 && (
            <p className={estilos.vacio}>No hubo ventas ese día.</p>
          )}
          {!cargandoDia && ventasDia.length > 0 && (
            <ul className={estilos.listaSimple}>
              {ventasDia.map((venta) => (
                <li key={venta.id} className={estilos.filaLista}>
                  <div>
                    <strong>
                      {venta.prenda_codigo} · {venta.prenda_nombre}
                    </strong>
                    <p>
                      {formatearFechaHora(venta.fecha_hora)}
                      {venta.anulada ? " · Anulada" : ""}
                    </p>
                  </div>
                  <span>{formatearCordobas(venta.monto)}</span>
                </li>
              ))}
            </ul>
          )}
        </section>
      )}
    </section>
  );
}
