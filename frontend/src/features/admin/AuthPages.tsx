import { useEffect, useState, type FormEvent } from "react";
import { Link, useNavigate, useSearchParams } from "react-router-dom";

import {
  iniciarSesion,
  obtenerSesion,
  restablecerPassword,
  solicitarRecuperacion,
} from "../../lib/adminApi";
import { mensajeDeError } from "../../lib/http";
import estilos from "./auth.module.css";

export function AdminLoginPage() {
  const navegar = useNavigate();
  const [correo, setCorreo] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState("");
  const [enviando, setEnviando] = useState(false);

  useEffect(() => {
    obtenerSesion()
      .then(() => navegar("/admin", { replace: true }))
      .catch(() => {
        // Sin sesión activa se muestra el formulario.
      });
  }, [navegar]);

  async function entrar(evento: FormEvent) {
    evento.preventDefault();
    setError("");
    setEnviando(true);
    try {
      await iniciarSesion(correo.trim(), password);
      navegar("/admin", { replace: true });
    } catch (fallo) {
      setError(mensajeDeError(fallo));
    } finally {
      setEnviando(false);
    }
  }

  return (
    <main className={estilos.pagina}>
      <section className={estilos.tarjeta} aria-labelledby="login-titulo">
        <header className={estilos.encabezado}>
          <p className={estilos.etiqueta}>Panel privado</p>
          <h1 id="login-titulo" className={estilos.titulo}>
            Entrar al panel
          </h1>
          <p className={estilos.descripcion}>
            Solo para la administradora de Pulpería Ciber Villa Holanda.
          </p>
        </header>

        <form className={estilos.formulario} onSubmit={entrar}>
          <label className={estilos.campo}>
            <span>Correo</span>
            <input
              type="email"
              autoComplete="username"
              required
              value={correo}
              onChange={(evento) => setCorreo(evento.target.value)}
            />
          </label>

          <label className={estilos.campo}>
            <span>Contraseña</span>
            <input
              type="password"
              autoComplete="current-password"
              required
              value={password}
              onChange={(evento) => setPassword(evento.target.value)}
            />
          </label>

          {error && (
            <p className={estilos.error} role="alert">
              {error}
            </p>
          )}

          <button className={estilos.boton} type="submit" disabled={enviando}>
            {enviando ? "Entrando…" : "Entrar"}
          </button>
        </form>

        <p className={estilos.pie}>
          <Link className={estilos.enlace} to="/admin/recuperar">
            Olvidé mi contraseña
          </Link>
          <Link className={estilos.enlace} to="/">
            Volver al catálogo
          </Link>
        </p>
      </section>
    </main>
  );
}

export function RecuperarPasswordPage() {
  const [correo, setCorreo] = useState("");
  const [mensaje, setMensaje] = useState("");
  const [error, setError] = useState("");
  const [enviando, setEnviando] = useState(false);

  async function solicitar(evento: FormEvent) {
    evento.preventDefault();
    setError("");
    setMensaje("");
    setEnviando(true);
    try {
      const respuesta = await solicitarRecuperacion(correo.trim());
      setMensaje(respuesta.mensaje);
    } catch (fallo) {
      setError(mensajeDeError(fallo));
    } finally {
      setEnviando(false);
    }
  }

  return (
    <main className={estilos.pagina}>
      <section className={estilos.tarjeta} aria-labelledby="recuperar-titulo">
        <header className={estilos.encabezado}>
          <p className={estilos.etiqueta}>Recuperación</p>
          <h1 id="recuperar-titulo" className={estilos.titulo}>
            Restablecer contraseña
          </h1>
          <p className={estilos.descripcion}>
            Te enviamos un enlace de un solo uso que vence en 30 minutos.
          </p>
        </header>

        <form className={estilos.formulario} onSubmit={solicitar}>
          <label className={estilos.campo}>
            <span>Correo de la administradora</span>
            <input
              type="email"
              autoComplete="username"
              required
              value={correo}
              onChange={(evento) => setCorreo(evento.target.value)}
            />
          </label>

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

          <button className={estilos.boton} type="submit" disabled={enviando}>
            {enviando ? "Enviando…" : "Enviar enlace"}
          </button>
        </form>

        <p className={estilos.volver}>
          <Link className={estilos.enlace} to="/admin/login">
            Volver al inicio de sesión
          </Link>
        </p>
      </section>
    </main>
  );
}

export function RestablecerPasswordPage() {
  const [parametros] = useSearchParams();
  const token = parametros.get("token") ?? "";
  const [password, setPassword] = useState("");
  const [confirmacion, setConfirmacion] = useState("");
  const [mensaje, setMensaje] = useState("");
  const [error, setError] = useState("");
  const [enviando, setEnviando] = useState(false);

  async function cambiar(evento: FormEvent) {
    evento.preventDefault();
    setError("");
    setMensaje("");

    if (!token) {
      setError("El enlace no incluye un token válido. Solicitá uno nuevo.");
      return;
    }
    if (password !== confirmacion) {
      setError("Las contraseñas no coinciden.");
      return;
    }

    setEnviando(true);
    try {
      const respuesta = await restablecerPassword(token, password);
      setMensaje(respuesta.mensaje);
    } catch (fallo) {
      setError(mensajeDeError(fallo));
    } finally {
      setEnviando(false);
    }
  }

  return (
    <main className={estilos.pagina}>
      <section className={estilos.tarjeta} aria-labelledby="restablecer-titulo">
        <header className={estilos.encabezado}>
          <p className={estilos.etiqueta}>Recuperación</p>
          <h1 id="restablecer-titulo" className={estilos.titulo}>
            Elegí una contraseña nueva
          </h1>
          <p className={estilos.descripcion}>
            Mínimo 8 caracteres. Al guardarla se cierran las sesiones abiertas.
          </p>
        </header>

        <form className={estilos.formulario} onSubmit={cambiar}>
          <label className={estilos.campo}>
            <span>Contraseña nueva</span>
            <input
              type="password"
              autoComplete="new-password"
              minLength={8}
              required
              value={password}
              onChange={(evento) => setPassword(evento.target.value)}
            />
          </label>

          <label className={estilos.campo}>
            <span>Repetir contraseña</span>
            <input
              type="password"
              autoComplete="new-password"
              minLength={8}
              required
              value={confirmacion}
              onChange={(evento) => setConfirmacion(evento.target.value)}
            />
          </label>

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

          <button className={estilos.boton} type="submit" disabled={enviando}>
            {enviando ? "Guardando…" : "Guardar contraseña"}
          </button>
        </form>

        <p className={estilos.volver}>
          <Link className={estilos.enlace} to="/admin/login">
            Ir al inicio de sesión
          </Link>
        </p>
      </section>
    </main>
  );
}
