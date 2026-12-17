# Pulpería Ciber Villa Holanda

Sitio público y panel administrativo para el catálogo de ropa de Ciber Villa Holanda en Masaya, Nicaragua. Las personas pueden consultar prendas y pedir información por WhatsApp sin crear cuenta. La única administradora gestiona apartados, ventas, clientes, configuración y métricas.

## Guía de la administradora

1. Entrar en `/admin/login` con el correo y la contraseña configurados.
2. En **Prendas**, buscar por código `CVH-XXXX` o por nombre. La búsqueda incluye el estado y la información del apartado activo.
3. En **Apartados**, crear un apartado después de confirmar por WhatsApp: indicar nombre, teléfono, prenda y origen. Si aplica anticipo, marcarlo al recibirlo.
4. Extender o cerrar un apartado desde su ficha. Al vencer, la prenda vuelve a estar disponible automáticamente al realizar una lectura o escritura de la API.
5. En **Clientes**, buscar por teléfono para ver recogidos, vencidos y no llegados. Activar o quitar "requiere anticipo" es una decisión manual; nunca bloquea un apartado.
6. En **Ventas**, registrar una venta directa o cerrar una venta desde un apartado. Anular una venta exige motivo y devuelve la prenda a disponible.
7. Consultar **Dashboard** y **Calendario** para totales diarios, semanales y mensuales, comparativas, categorías, sexos, prendas más vendidas e interés de WhatsApp.
8. En **Configuración**, cambiar el plazo, horario por día, anticipo general, política de devoluciones, WhatsApp y dirección. También se pueden editar, crear o borrar preguntas frecuentes.

## Guía para clientes

- Ver el catálogo público, usar filtros y leer las preguntas frecuentes.
- Las prendas vendidas no aparecen. Las apartadas muestran "Apartado temporalmente".
- El botón **Pedir por WhatsApp** abre el chat con un mensaje prellenado sobre la prenda. No pide nombre, teléfono ni crea apartados desde el sitio.
- Los apartados los crea la administradora después de confirmar por WhatsApp. El pago es en efectivo al recoger; no hay envíos ni pagos en línea.

## Arquitectura

| Parte | Servicio/Tecnología | Plan |
|---|---|---|
| Frontend | React 18, TypeScript y Vite; Render Static Site | Gratuito |
| Backend | Python 3.12 y FastAPI; Render Web Service | Gratuito, con suspensión por inactividad |
| Base de datos | PostgreSQL 16 en Neon o Postgres Docker | Gratuito/Local |
| Fotos | `bytea` en PostgreSQL, sin almacenamiento externo | Incluido |
| Recuperación | Gmail SMTP con contraseña de aplicación | Gratuito |
| Repositorio | GitHub, ramas y pull requests | Gratuito |

El servidor usa el rewrite `/api/*` hacia el backend para conservar la cookie de sesión en el mismo origen. Las rutas públicas no requieren autenticación y no devuelven teléfonos, nombres ni dirección IP.

## Reglas de negocio

- El catálogo público muestra solo prendas disponibles o apartadas.
- Un apartado dura hasta `apartado_horas` dentro del horario de atención y vence como máximo al cierre del mismo día. Si se registra fuera de horario, el plazo empieza en la próxima apertura.
- Los apartados vencidos pasan a `vencida` y liberan la prenda. La revisión ocurre dentro de cada lectura/escritura relevante de la API; no usa cron ni `pg_cron`.
- Un cliente marcado con anticipo o bajo la configuración general queda `pendiente` hasta que se confirme el anticipo.
- El anticipo recibido registra el 50% como ingreso parcial; al completar la compra se actualiza la misma venta. Si el apartado se cancela o vence, el anticipo permanece registrado hasta que se anule manualmente por devolución.
- Dos estados `vencida` o `no_llego` generan una alerta manual. Nunca impiden crear otro apartado.
- Los datos de clientes se retienen 12 meses desde su último apartado. Las ventas conservan su monto y se separan del apartado eliminado.
- Las devoluciones anulan la venta, conservan el registro y devuelven la prenda a disponible.
- Las métricas excluyen ventas anuladas y solo representan ropa registrada en el sistema.

## Ejecutar localmente

Requisitos: Docker Compose, Python 3.12 y Node.js 22 o compatible.

```bash
docker compose up -d db
cp .env.example .env

cd backend
python -m venv .venv
source .venv/bin/activate
pip install -e '.[dev]'
alembic upgrade head
uvicorn app.main:app --reload --port 8000

# En otra terminal:
cd frontend
npm install
npm run dev -- --host 0.0.0.0
```

El frontend espera que `/api/*` llegue al backend. En desarrollo se puede configurar el rewrite o el proxy de Vite.

## Ejecutar pruebas

```bash
cd backend
pytest -q

cd ../frontend
npm test
npm run build
```

Las pruebas de integración de backend requieren PostgreSQL real y `TEST_DATABASE_URL`:

```bash
TEST_DATABASE_URL=postgresql+psycopg://postgres:postgres@localhost:5432/ciber_villa_holanda pytest -q
```

## Variables de entorno y secretos

Copiar `.env.example` y completar solo valores locales o secretos propios. Nunca subir `.env`, teléfonos reales, contraseñas, hashes personales ni datos de clientes.

- `DATABASE_URL`: cadena de PostgreSQL de Neon o local.
- `TEST_DATABASE_URL`: PostgreSQL exclusivo para las pruebas.
- `SECRET_KEY`: clave aleatoria fuerte para sesiones.
- `ADMIN_CORREO` y `ADMIN_PASSWORD`: datos de la cuenta administradora inicial.
- `SMTP_HOST`, `SMTP_PORT`, `SMTP_USER`, `SMTP_PASSWORD` y `SMTP_FROM`: Gmail SMTP.
- `CORS_ORIGINS`: orígenes permitidos.

Gmail requiere verificación en dos pasos y una contraseña de aplicación propia. Revisar los límites vigentes de Gmail, Neon y Render antes de publicar.

## Desplegar

1. Crear un proyecto en Neon y copiar su cadena de conexión. El plan Free es permanente y no requiere tarjeta según la información actual de Neon; respetar sus límites de almacenamiento y uso.
2. En Render, crear un **Web Service** desde la rama `main`, con directorio raíz `backend` y Dockerfile `./Dockerfile`. Elegir el plan **Free**. Si Render solicita una tarjeta o muestra un costo, detenerse antes de confirmar.
3. En las variables del Web Service, configurar `DATABASE_URL` con la URL de Neon y el driver `postgresql+psycopg://`; generar `SECRET_KEY` localmente con `python -c "import secrets; print(secrets.token_urlsafe(48))"` y guardarla como secreto. También definir `SESSION_COOKIE_SECURE=true` y `TIMEZONE=America/Managua`.
4. En **Start Command**, usar `alembic upgrade head && uvicorn app.main:app --host 0.0.0.0 --port ${PORT:-8000}`. Así se aplican las migraciones antes de iniciar la API en cada despliegue. Esperar a que el servicio quede disponible y copiar su URL `https://<servicio>.onrender.com`.
5. Crear un **Static Site** desde la misma rama `main`, con directorio raíz `frontend`, comando de compilación `npm ci && npm run build` y directorio publicado `dist`. `VITE_API_BASE_URL` puede quedar como `/api`.
6. En las reglas de **Redirects/Rewrites** del Static Site, agregar primero `/api/*` → `https://<servicio>.onrender.com/api/*` como **Rewrite**. Agregar después `/*` → `/index.html` como **Rewrite** para que las rutas del panel funcionen al recargar. El proxy `/api` mantiene las solicitudes en el mismo origen.
7. Una vez que el Static Site esté desplegado, crear la cuenta administradora contra la base Neon. Desde `backend`, leer la cadena de conexión sin mostrarla ni guardarla en el historial:

   ```bash
   read -r -s -p "URL de Neon (postgresql+psycopg://...): " DATABASE_URL; echo
   export DATABASE_URL
   .venv/bin/python -m app.cli crear-admin --correo correo-de-la-administradora
   unset DATABASE_URL
   ```

   El comando pide la contraseña dos veces y almacena solo su hash. Iniciar sesión en `https://<sitio>.onrender.com/admin/login`.
8. La recuperación de contraseña por correo requiere configurar `SMTP_HOST`, `SMTP_PORT`, `SMTP_USER`, `SMTP_PASSWORD`, `SMTP_FROM` y `APP_BASE_URL` en el Web Service. Hasta entonces, cambiar la contraseña con `python -m app.cli cambiar-password --correo correo-de-la-administradora` conectado a Neon.

Los servicios Free de Render se suspenden tras inactividad y pueden tardar alrededor de un minuto en despertar; Render los considera adecuados para pruebas y proyectos personales, no ofrece disponibilidad garantizada para producción. Mantener las fotos y demás datos en Neon, nunca en el disco efímero del servicio.

## Limitaciones del plan gratuito

- Render Web Service gratuito duerme después de aproximadamente 15 minutos sin tráfico. La primera petición puede tardar entre 30 y 60 segundos.
- Neon puede suspender actividad o aplicar límites de almacenamiento según su plan. Revisar la documentación actual antes de depender de él.
- Gmail limita los envíos diarios y requiere configuración de seguridad externa.
- No existe garantía de entrega de mensajes de WhatsApp ni de que una persona llegue dentro del plazo.

## Privacidad y publicación

El sistema administra datos personales de clientes: nombre del último apartado, teléfono normalizado, notas internas y historial de apartados. Los datos públicos no exponen esa información. Antes de publicar, revisar la Ley 787 de Nicaragua y los requisitos legales aplicables a la protección de datos. Conservar estos datos solo por las reglas de retención y permitir borrado manual administrativo.

No se usa analítica externa. El `noindex` puede evitar indexación de motores, pero no es una medida de privacidad: el sitio puede ser reenviado, compartido o guardado en capturas. Proteger las cuentas y no publicar teléfonos o capturas sensibles.

## Prueba manual mínima

**Cliente**

- Abrir catálogo en 360 px, 768 px y 1280 px.
- Confirmar que vendidas no aparecen y apartadas muestran "Apartado temporalmente".
- Verificar filtros, buscador y FAQ. Abrir una pregunta debe registrar un evento anónimo.
- Pulsar "Pedir por WhatsApp" y confirmar el texto, código y teléfono correcto.

**Administradora**

- Crear, extender y cerrar apartados.
- Verificar vencimiento automático al consultar o escribir.
- Registrar venta directa y venta de apartado.
- Anular una venta y confirmar que la prenda vuelve disponible.
- Marcar dos incumplimientos o un cliente manualmente con anticipo.
- Revisar ventas, dashboard, calendario y configuración.
- Cambiar una configuración y confirmar su entrada en el historial.

Navegadores objetivo: Chrome/Edge actuales y Safari móvil actual. Las tarjetas reemplazan tablas en celular y la navegación cambia a barra lateral en escritorio.

## Revertir cambios

Desde `main`, revertir un commit sin reescribir historial:

```bash
git revert <sha-del-commit>
```

Para revertir un merge completo:

```bash
git revert -m 1 <sha-del-merge>
```
