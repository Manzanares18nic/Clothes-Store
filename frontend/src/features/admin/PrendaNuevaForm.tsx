import { useState, type FormEvent } from "react";

import type { PrendaAdmin } from "../../lib/adminApi";
import { crearPrenda, editarPrenda } from "../../lib/adminApi";
import { mensajeDeError } from "../../lib/http";
import {
  SEXOS,
  TALLAS,
  etiquetaCategoria,
  etiquetaSexo,
} from "../catalogo/constantes";
import estilos from "./panel.module.css";

interface PrendaNuevaFormProps {
  alCrear: (prenda: PrendaAdmin) => void;
  alCancelar: () => void;
  categorias: string[];
  prenda?: PrendaAdmin;
}

interface DatosFormulario {
  nombre: string;
  talla: string;
  precio: string;
  categoria: string;
  sexo: string;
}

const INICIAL: DatosFormulario = {
  nombre: "",
  talla: "M",
  precio: "",
  categoria: "camisas",
  sexo: "unisex",
};

async function comprimirFoto(foto: File): Promise<File> {
  if (foto.size > 15 * 1024 * 1024) {
    throw new Error("La foto original no puede superar 15 MB.");
  }

  const imagen = await createImageBitmap(foto);
  try {
    const escala = Math.min(1, 1280 / Math.max(imagen.width, imagen.height));
    const lienzo = document.createElement("canvas");
    lienzo.width = Math.max(1, Math.round(imagen.width * escala));
    lienzo.height = Math.max(1, Math.round(imagen.height * escala));
    const contexto = lienzo.getContext("2d");
    if (!contexto) throw new Error("No se pudo procesar la foto.");

    contexto.drawImage(imagen, 0, 0, lienzo.width, lienzo.height);
    const blob = await new Promise<Blob | null>((resolver) =>
      lienzo.toBlob(resolver, "image/jpeg", 0.82)
    );
    if (!blob) throw new Error("No se pudo comprimir la foto.");
    return new File([blob], "foto-prenda.jpg", { type: "image/jpeg" });
  } finally {
    imagen.close();
  }
}

export function PrendaNuevaForm({
  alCrear,
  alCancelar,
  categorias,
  prenda,
}: PrendaNuevaFormProps) {
  const [datos, setDatos] = useState<DatosFormulario>(() =>
    prenda
      ? {
          nombre: prenda.nombre,
          talla: prenda.talla,
          precio: String(prenda.precio),
          categoria: prenda.categoria,
          sexo: prenda.sexo,
        }
      : { ...INICIAL, categoria: categorias[0] ?? INICIAL.categoria }
  );
  const [foto, setFoto] = useState<File | null>(null);
  const [quitarFoto, setQuitarFoto] = useState(false);
  const [guardando, setGuardando] = useState(false);
  const [error, setError] = useState("");

  async function guardar(evento: FormEvent) {
    evento.preventDefault();
    setGuardando(true);
    setError("");
    try {
      const fotoComprimida = foto ? await comprimirFoto(foto) : undefined;
      const datosPrenda = {
        nombre: datos.nombre.trim(),
        talla: datos.talla,
        precio: Number(datos.precio),
        categoria: datos.categoria,
        sexo: datos.sexo,
      };
      let creada: PrendaAdmin;
      if (prenda) {
        creada = await editarPrenda(prenda.id, {
          ...datosPrenda,
          foto: fotoComprimida,
          quitar_foto: quitarFoto,
        });
      } else {
        if (!fotoComprimida) {
          throw new Error("Seleccioná una foto para la prenda.");
        }
        creada = await crearPrenda({
          ...datosPrenda,
          foto: fotoComprimida,
        });
      }
      alCrear(creada);
    } catch (fallo) {
      setError(mensajeDeError(fallo));
    } finally {
      setGuardando(false);
    }
  }

  return (
    <form className={estilos.formulario} onSubmit={guardar}>
      <h3
        id={prenda ? "editar-prenda-titulo" : undefined}
        className={estilos.formularioTitulo}
      >
        {prenda ? `Editar ${prenda.codigo}` : "Agregar prenda al catálogo"}
      </h3>
      <div className={estilos.formularioGrid}>
        <label className={estilos.campo}>
          <span>Nombre</span>
          <input
            required
            maxLength={160}
            pattern="[^0-9]*"
            value={datos.nombre}
            onChange={(evento) =>
              setDatos((actual) => ({
                ...actual,
                nombre: evento.target.value.replace(/[0-9]/g, ""),
              }))
            }
          />
        </label>

        <label className={estilos.campo}>
          <span>Talla</span>
          <select
            value={datos.talla}
            onChange={(evento) =>
              setDatos((actual) => ({ ...actual, talla: evento.target.value }))
            }
          >
            {TALLAS.map((talla) => (
              <option key={talla} value={talla}>
                {talla}
              </option>
            ))}
          </select>
        </label>

        <label className={estilos.campo}>
          <span>Precio (C$)</span>
          <input
            type="number"
            min={1}
            max={1_000_000}
            step={1}
            required
            value={datos.precio}
            onChange={(evento) =>
              setDatos((actual) => ({ ...actual, precio: evento.target.value }))
            }
          />
        </label>

        <label className={estilos.campo}>
          <span>Categoría</span>
          <select
            value={datos.categoria}
            onChange={(evento) =>
              setDatos((actual) => ({
                ...actual,
                categoria: evento.target.value,
              }))
            }
          >
            {categorias.map((categoria) => (
              <option key={categoria} value={categoria}>
                {etiquetaCategoria(categoria)}
              </option>
            ))}
          </select>
        </label>

        <label className={estilos.campo}>
          <span>Para</span>
          <select
            value={datos.sexo}
            onChange={(evento) =>
              setDatos((actual) => ({ ...actual, sexo: evento.target.value }))
            }
          >
            {SEXOS.map((sexo) => (
              <option key={sexo} value={sexo}>
                {etiquetaSexo(sexo)}
              </option>
            ))}
          </select>
        </label>

        <label className={estilos.campo}>
          <span>Foto {prenda ? "nueva" : "obligatoria"}</span>
          <input
            type="file"
            accept="image/jpeg,image/png,image/webp"
            required={!prenda}
            onChange={(evento) => {
              setFoto(evento.target.files?.[0] ?? null);
              setQuitarFoto(false);
            }}
          />
          <small>Se comprime antes de guardarse en la base de datos.</small>
        </label>
        {prenda?.foto_url && (
          <label className={estilos.checkbox}>
            <input
              type="checkbox"
              checked={quitarFoto}
              onChange={(evento) => setQuitarFoto(evento.target.checked)}
            />
            Quitar foto actual
          </label>
        )}
      </div>

      {error && (
        <p className={estilos.error} role="alert">
          {error}
        </p>
      )}

      <div className={estilos.accionesForm}>
        <button
          type="submit"
          className={estilos.boton}
          disabled={guardando}
        >
          {guardando
            ? "Guardando…"
            : prenda
              ? "Guardar cambios"
              : "Guardar prenda"}
        </button>
        <button
          type="button"
          className={estilos.botonSecundario}
          disabled={guardando}
          onClick={alCancelar}
        >
          Cancelar
        </button>
      </div>
    </form>
  );
}
