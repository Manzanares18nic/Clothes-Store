import type { OrigenEvento, PrendaPublica } from "../../lib/api";
import { registrarEvento } from "../../lib/api";
import {
  construirEnlaceWhatsApp,
  construirMensajePrenda,
} from "../../lib/whatsapp";
import { etiquetaCategoria, etiquetaSexo } from "./constantes";
import estilos from "./catalogo.module.css";

interface Props {
  prenda: PrendaPublica;
  telefono: string;
  origen: OrigenEvento;
}

export function PrendaCard({ prenda, telefono, origen }: Props) {
  const enlace = construirEnlaceWhatsApp(
    telefono,
    construirMensajePrenda(prenda)
  );

  function pedirPorWhatsApp() {
    void registrarEvento({
      tipo: "pedir_whatsapp",
      prenda_id: prenda.id,
      origen,
    });
  }

  return (
    <li className={estilos.tarjeta}>
      <div className={estilos.fotoMarco}>
        {prenda.foto_url ? (
          <img
            className={estilos.foto}
            src={prenda.foto_url}
            alt={`Foto de ${prenda.nombre}`}
            loading="lazy"
          />
        ) : (
          <span className={estilos.sinFoto}>Sin foto</span>
        )}
        {prenda.estado === "apartada" && (
          <span className={estilos.etiquetaApartada}>Apartado</span>
        )}
      </div>

      <div className={estilos.tarjetaCuerpo}>
        <p className={estilos.codigo}>{prenda.codigo}</p>
        <h3 className={estilos.nombre}>{prenda.nombre}</h3>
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
        <p className={estilos.precio}>
          C$ {prenda.precio.toLocaleString("es-NI")}
        </p>
        {prenda.estado === "disponible" ? (
          <a
            className={estilos.botonWhatsApp}
            href={enlace}
            target="_blank"
            rel="noopener noreferrer"
            onClick={pedirPorWhatsApp}
          >
            Apartar por WhatsApp
          </a>
        ) : (
          <p className={estilos.mensajeApartada} role="status">
            Apartada temporalmente.
          </p>
        )}
      </div>
    </li>
  );
}
