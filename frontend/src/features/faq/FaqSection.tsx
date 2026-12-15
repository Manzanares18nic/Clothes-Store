import { useState } from "react";

import type { FaqPublica, OrigenEvento } from "../../lib/api";
import { registrarEvento } from "../../lib/api";
import { construirEnlaceWhatsApp } from "../../lib/whatsapp";
import estilos from "./faq.module.css";

interface Props {
  faqs: FaqPublica[];
  telefono: string;
  origen: OrigenEvento;
}

export function FaqSection({ faqs, telefono, origen }: Props) {
  const [abierta, setAbierta] = useState<string | null>(null);

  function alternar(faq: FaqPublica) {
    const seAbre = abierta !== faq.id;
    setAbierta(seAbre ? faq.id : null);
    if (seAbre) {
      void registrarEvento({ tipo: "faq_abierta", origen });
    }
  }

  const visibles = faqs.filter((faq) => faq.respuesta.trim() !== "");
  if (visibles.length === 0) return null;

  return (
    <section className={estilos.seccion} aria-labelledby="faq-titulo">
      <h2 id="faq-titulo" className={estilos.titulo}>
        Preguntas frecuentes
      </h2>

      <ul className={estilos.lista}>
        {visibles.map((faq) => {
          const estaAbierta = abierta === faq.id;
          const panelId = `faq-respuesta-${faq.id}`;
          return (
            <li key={faq.id} className={estilos.item}>
              <h3 className={estilos.preguntaTitulo}>
                <button
                  type="button"
                  className={estilos.pregunta}
                  aria-expanded={estaAbierta}
                  aria-controls={panelId}
                  onClick={() => alternar(faq)}
                >
                  <span>{faq.pregunta}</span>
                  <span aria-hidden="true" className={estilos.icono}>
                    {estaAbierta ? "−" : "+"}
                  </span>
                </button>
              </h3>
              {estaAbierta && (
                <div id={panelId} className={estilos.respuesta}>
                  {faq.respuesta}
                </div>
              )}
            </li>
          );
        })}
      </ul>

      <p className={estilos.otraPregunta}>
        ¿Tenés otra pregunta?{" "}
        <a
          href={construirEnlaceWhatsApp(telefono)}
          target="_blank"
          rel="noopener noreferrer"
        >
          Escribinos por WhatsApp
        </a>
      </p>
    </section>
  );
}
