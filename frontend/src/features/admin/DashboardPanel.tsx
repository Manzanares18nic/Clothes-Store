import { useEffect, useMemo, useState, type FormEvent } from "react";

import type { DashboardVentas, VistaDashboard } from "../../lib/adminApi";
import { obtenerDashboard } from "../../lib/adminApi";
import {
  fechaLocalISO,
  formatearCordobas,
  formatearDecimal,
  formatearPorcentaje,
  primerDiaMesISO,
} from "../../lib/fechas";
import { mensajeDeError } from "../../lib/http";
import { etiquetaCategoria, etiquetaSexo } from "../catalogo/constantes";
import estilos from "./panel.module.css";

function etiquetaPunto(valor: string, vista: VistaDashboard): string {
  if (vista === "mes") {
    const [anio, mes] = valor.split("-");
    return `${mes}/${anio.slice(2)}`;
  }
  const [, mes, dia] = valor.split("-");
  return `${dia}/${mes}`;
}

export function DashboardPanel() {
  const [desde, setDesde] = useState(primerDiaMesISO());
  const [hasta, setHasta] = useState(fechaLocalISO());
  const [vista, setVista] = useState<VistaDashboard>("dia");
  const [datos, setDatos] = useState<DashboardVentas | null>(null);
  const [cargando, setCargando] = useState(true);
  const [error, setError] = useState("");

  async function cargar(filtro = { desde, hasta, vista }) {
    setCargando(true);
    setError("");
    try {
      setDatos(await obtenerDashboard(filtro));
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

  function filtrar(evento: FormEvent) {
    evento.preventDefault();
    void cargar({ desde, hasta, vista });
  }

  const maximo = useMemo(
    () => Math.max(1, ...(datos?.serie.map((punto) => punto.total) ?? [0])),
    [datos]
  );

  return (
    <section className={estilos.seccion} aria-labelledby="dashboard-titulo">
      <div className={estilos.seccionCabecera}>
        <h2 id="dashboard-titulo" className={estilos.seccionTitulo}>
          Dashboard de ventas
        </h2>
      </div>

      <p className={estilos.advertencia}>
        {datos?.advertencia ??
          "Estas cifras solo incluyen la ropa registrada en el sistema. No incluyen las ventas de la pulpería."}
      </p>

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
          <label className={estilos.campo}>
            <span>Agrupar por</span>
            <select
              value={vista}
              onChange={(evento) =>
                setVista(evento.target.value as VistaDashboard)
              }
            >
              <option value="dia">Día</option>
              <option value="semana">Semana</option>
              <option value="mes">Mes</option>
            </select>
          </label>
          <button
            type="submit"
            className={estilos.boton}
            disabled={cargando}
          >
            Actualizar
          </button>
        </div>
      </form>

      {cargando && <p className={estilos.vacio}>Calculando métricas…</p>}

      {datos && (
        <>
          <dl className={estilos.metricasCuatro}>
            <div className={estilos.metrica}>
              <dt>Hoy</dt>
              <dd>{formatearCordobas(datos.hoy.total)}</dd>
              <small>{datos.hoy.ventas} ventas</small>
            </div>
            <div className={estilos.metrica}>
              <dt>Esta semana</dt>
              <dd>{formatearCordobas(datos.semana.total)}</dd>
              <small>{datos.semana.ventas} ventas</small>
            </div>
            <div className={estilos.metrica}>
              <dt>Este mes</dt>
              <dd>{formatearCordobas(datos.mes.total)}</dd>
              <small>{datos.mes.ventas} ventas</small>
            </div>
            <div className={estilos.metrica}>
              <dt>Rango elegido</dt>
              <dd>{formatearCordobas(datos.rango.total)}</dd>
              <small>{datos.rango.ventas} ventas</small>
            </div>
          </dl>

          <dl className={estilos.filaMetricas}>
            <div className={estilos.metrica}>
              <dt>Ticket promedio del rango</dt>
              <dd>{formatearCordobas(datos.rango.ticket_promedio)}</dd>
            </div>
            <div className={estilos.metrica}>
              <dt>Eventos “Pedir por WhatsApp”</dt>
              <dd>{datos.interes_whatsapp}</dd>
              <small>Interés del catálogo en el rango</small>
            </div>
          </dl>

          <section className={estilos.bloque}>
            <h3 className={estilos.formularioTitulo}>
              Comparativas del mes
            </h3>
            <ul className={estilos.listaSimple}>
              {datos.comparativas.map((comparativa) => (
                <li key={comparativa.etiqueta} className={estilos.filaLista}>
                  <div>
                    <strong>{comparativa.etiqueta}</strong>
                    <p>
                      {formatearCordobas(comparativa.total_actual)} contra{" "}
                      {formatearCordobas(comparativa.total_anterior)}
                    </p>
                  </div>
                  <span
                    className={
                      comparativa.variacion_porcentaje !== null &&
                      comparativa.variacion_porcentaje < 0
                        ? estilos.variacionNegativa
                        : estilos.variacionPositiva
                    }
                  >
                    {formatearPorcentaje(
                      comparativa.variacion_porcentaje
                    )}
                  </span>
                </li>
              ))}
            </ul>
          </section>

          <section className={estilos.bloque}>
            <h3 className={estilos.formularioTitulo}>
              Ventas por {datos.vista}
            </h3>
            <div className={estilos.grafico} role="img" aria-label="Gráfica de ventas">
              {datos.serie.map((punto) => {
                const altura = Math.max(
                  2,
                  Math.round((punto.total / maximo) * 100)
                );
                return (
                  <div key={punto.etiqueta} className={estilos.barraItem}>
                    <span className={estilos.barraValor}>
                      {punto.total > 0
                        ? formatearDecimal(punto.total)
                        : ""}
                    </span>
                    <div className={estilos.barraPista}>
                      <div
                        className={estilos.barraRelleno}
                        style={{ height: `${altura}%` }}
                        title={`${formatearCordobas(punto.total)} en ${
                          punto.ventas
                        } ventas`}
                      />
                    </div>
                    <span className={estilos.barraEtiqueta}>
                      {etiquetaPunto(punto.etiqueta, datos.vista)}
                    </span>
                  </div>
                );
              })}
            </div>
          </section>

          <div className={estilos.dosColumnas}>
            <section className={estilos.bloque}>
              <h3 className={estilos.formularioTitulo}>Total por categoría</h3>
              {datos.categorias.length === 0 ? (
                <p className={estilos.vacio}>Sin ventas en el rango.</p>
              ) : (
                <ul className={estilos.listaSimple}>
                  {datos.categorias.map((categoria) => (
                    <li key={categoria.categoria} className={estilos.filaLista}>
                      <span>{etiquetaCategoria(categoria.categoria)}</span>
                      <strong>{formatearCordobas(categoria.total)}</strong>
                    </li>
                  ))}
                </ul>
              )}
            </section>

            <section className={estilos.bloque}>
              <h3 className={estilos.formularioTitulo}>Total por público</h3>
              {datos.sexos.length === 0 ? (
                <p className={estilos.vacio}>Sin ventas en el rango.</p>
              ) : (
                <ul className={estilos.listaSimple}>
                  {datos.sexos.map((sexo) => (
                    <li key={sexo.sexo} className={estilos.filaLista}>
                      <span>{etiquetaSexo(sexo.sexo)}</span>
                      <strong>{formatearCordobas(sexo.total)}</strong>
                    </li>
                  ))}
                </ul>
              )}
            </section>
          </div>

          <div className={estilos.dosColumnas}>
            <section className={estilos.bloque}>
              <h3 className={estilos.formularioTitulo}>Prendas más vendidas</h3>
              {datos.top_prendas.length === 0 ? (
                <p className={estilos.vacio}>Sin ventas en el rango.</p>
              ) : (
                <ul className={estilos.listaSimple}>
                  {datos.top_prendas.map((prenda) => (
                    <li key={prenda.prenda_id} className={estilos.filaLista}>
                      <div>
                        <strong>{prenda.codigo}</strong>
                        <p>{prenda.nombre}</p>
                      </div>
                      <span>
                        {prenda.ventas} · {formatearCordobas(prenda.total)}
                      </span>
                    </li>
                  ))}
                </ul>
              )}
            </section>

            <section className={estilos.bloque}>
              <h3 className={estilos.formularioTitulo}>
                Sin venta hace más de 60 días
              </h3>
              {datos.sin_venta_60_dias.length === 0 ? (
                <p className={estilos.vacio}>
                  Todo el inventario registrado tiene ventas recientes.
                </p>
              ) : (
                <ul className={estilos.listaSimple}>
                  {datos.sin_venta_60_dias.map((prenda) => (
                    <li key={prenda.prenda_id} className={estilos.filaLista}>
                      <div>
                        <strong>{prenda.codigo}</strong>
                        <p>{prenda.nombre}</p>
                      </div>
                      <span>
                        {prenda.dias_sin_venta === null
                          ? "Nunca vendida"
                          : `${prenda.dias_sin_venta} días`}
                      </span>
                    </li>
                  ))}
                </ul>
              )}
            </section>
          </div>
        </>
      )}
    </section>
  );
}
