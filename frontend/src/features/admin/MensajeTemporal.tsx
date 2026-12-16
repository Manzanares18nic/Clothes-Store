import { useEffect, useRef } from "react";

import estilos from "./panel.module.css";

interface MensajeTemporalProps {
  mensaje: string;
  alCerrar: () => void;
}

export function MensajeTemporal({
  mensaje,
  alCerrar,
}: MensajeTemporalProps) {
  const alCerrarRef = useRef(alCerrar);
  alCerrarRef.current = alCerrar;

  useEffect(() => {
    const temporizador = window.setTimeout(
      () => alCerrarRef.current(),
      3000
    );
    return () => window.clearTimeout(temporizador);
  }, [mensaje]);

  return (
    <div className={estilos.mensaje} role="status">
      <span>{mensaje}</span>
      <button
        type="button"
        className={estilos.cerrarMensaje}
        aria-label="Cerrar mensaje"
        onClick={alCerrar}
      >
        ×
      </button>
    </div>
  );
}
