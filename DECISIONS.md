# DECISIONS — Pulpería Ciber Villa Holanda

Registro corto de decisiones técnicas y de arquitectura del proyecto.

---

### 1. FastAPI (Python 3.12) en lugar de Spring Boot (Java)
- **Fecha:** 2026-12-13
- **Contexto:** Se necesita un backend gratuito en Render Web Service (512 MB RAM) con arranque ágil tras suspensión por inactividad y desarrollo rápido con SQLAlchemy 2.x y Alembic.
- **Decisión:** Usar **Python 3.12 + FastAPI + Pydantic + SQLAlchemy 2.x + Alembic** en lugar de Spring Boot o Java.
- **Consecuencias:** Menor consumo de memoria en capa gratuita, tipado estricto con Pydantic, pruebas de integración directas con `pytest` y `httpx` sobre PostgreSQL en Docker.

### 2. PostgreSQL en Neon en lugar de Supabase o Render Postgres
- **Fecha:** 2026-12-13
- **Contexto:** El servicio debe operar sin costo alguno. Render Postgres gratuito caduca a los 30 días y la arquitectura anterior dependía de Supabase.
- **Decisión:** Usar **Neon (PostgreSQL gratuito)** para producción y Docker Compose (Postgres) para desarrollo/pruebas locales, eliminando Supabase por completo.
- **Consecuencias:** Persistencia gratuita sin caducidad de 30 días ni vendor lock-in con Supabase; se debe monitorear el límite de almacenamiento e inactividad de Neon.

### 3. Sin Row Level Security (RLS)
- **Fecha:** 2026-12-13
- **Contexto:** Todo el acceso a datos pasa ahora por FastAPI y no hay consultas directas desde el navegador hacia la base de datos.
- **Decisión:** No utilizar **RLS**; la autorización se valida en los endpoints de FastAPI mediante cookie de sesión administrativa y separación explícita entre `/api/publico/*` y `/api/admin/*`.
- **Consecuencias:** Consultas SQL, agregaciones de dashboard y transacciones (`SELECT ... FOR UPDATE`) más simples y portables; exige cobertura de pruebas para garantizar `401` sin sesión y cero fugas de PII en rutas públicas.

### 4. Sin formulario con teléfono ni nombre en la web pública
- **Fecha:** 2026-12-13
- **Contexto:** En una etapa previa se contempló un formulario web público de apartados que pedía nombre y teléfono y generaba códigos `AP-XXXX`.
- **Decisión:** Eliminar todo formulario público con datos personales; el botón **"Pedir por WhatsApp"** abre `wa.me/50586352230` con el código `CVH-XXXX` de la prenda y registra solo un evento anónimo `pedir_whatsapp`.
- **Consecuencias:** Menor fricción para vecinos en WhatsApp, menos superficie de spam/privacidad en la web pública, y la administradora crea los apartados desde `/admin` al confirmar el mensaje.

### 5. Configuración editable en base de datos
- **Fecha:** 2026-12-13
- **Contexto:** Horarios de atención, plazo de apartado, política de devoluciones, anticipo general, WhatsApp, dirección y FAQ pueden cambiar sin redesplegar código.
- **Decisión:** Almacenar toda la configuración operativa en la tabla `configuracion` (con tabla de historial de cambios) y las preguntas en `faq`, manteniendo en código únicamente valores de respaldo para la carga inicial.
- **Consecuencias:** La administradora ajusta reglas desde `/admin` en tiempo real y queda auditoría de cada modificación.

### 6. Vencimiento transaccional al leer y escribir en la API (sin cron)
- **Fecha:** 2026-12-13
- **Contexto:** El backend gratuito de Render se suspende tras 15 minutos sin tráfico y se busca evitar dependencias de tareas programadas externas o `pg_cron`.
- **Decisión:** Ejecutar el vencimiento dentro de la API en cada lectura o escritura relevante (marcando como `vencida` los apartados expirados y devolviendo la prenda a `disponible` en la misma transacción, además de evaluar `vence_en` al responder consultas).
- **Consecuencias:** Cero costo de infraestructura en cron jobs y estado siempre consistente al instante en que alguien consulta o aparta, aun si el servidor estuvo dormido.

### 7. Cálculo de horario y tope de vencimiento en el mismo día
- **Fecha:** 2026-12-13
- **Contexto:** Los horarios varían entre lunes-sábado (`08:00–21:30`) y domingo (`10:00–21:00`) en zona `America/Managua`, y un apartado creado de noche no debe vencer de madrugada.
- **Decisión:** El plazo corre únicamente dentro del horario de atención; si el apartado se crea cuando el local está cerrado, `inicio` = próxima apertura; `vence_en` = `inicio + apartado_horas` contando solo minutos dentro del horario configurado y **nunca pasa del cierre del día en que empezó a correr**.
- **Consecuencias:** Regla justa y predecible para el horario del local; requiere pruebas unitarias exhaustivas (`pytest`) cubriendo cierre nocturno, domingo y cambio de día.

### 8. Una sola cuenta administradora y eliminación del dispositivo de turno
- **Fecha:** 2026-12-13
- **Contexto:** Se había diseñado un esquema multi-usuario con cuenta compartida de dispositivo de turno y PIN de 4 dígitos por trabajador.
- **Decisión:** Eliminar roles, turnos y dispositivo de turno. Existirá **una única cuenta administradora** con correo, contraseña (`argon2-cffi`) y recuperación por enlace de un solo uso vía Gmail SMTP.
- **Consecuencias:** Modelo de acceso y auditoría mucho más simple; la estructura queda limpia sin complejidad innecesaria mientras no haya múltiples empleados operando por separado.

### 9. Anticipo manual por cliente (alerta, sin bloqueo automático)
- **Fecha:** 2026-12-13
- **Contexto:** Algunos clientes acumulan apartados vencidos o `no_llego`, pero no conviene bloquear automáticamente a vecinos ni cobrar en línea.
- **Decisión:** Mostrar alerta en `/admin` cuando un teléfono tenga 2 o más apartados `vencida`/`no_llego` y permitir a la administradora activar manualmente `requiere_anticipo` por cliente (o globalmente).
- **Consecuencias:** El cliente marcado queda en estado `pendiente` hasta confirmar anticipo (los demás pasan directo a `confirmada`), manteniendo criterio humano sin rechazos automáticos.

### 10. Fotos comprimidas almacenadas en Neon Postgres
- **Fecha:** 2026-12-13
- **Contexto:** Render Web Service gratuito tiene sistema de archivos efímero y no se permite Supabase Storage ni servicios pagos.
- **Decisión:** Comprimir la foto en el navegador antes de subirla y almacenarla en **Neon Postgres** (`bytea` + MIME type), servida desde FastAPI con cabeceras de caché HTTP.
- **Consecuencias:** Las imágenes persisten aunque Render duerma o redespliegue sin servicios externos; obliga a comprimir bien las fotos para cuidar la cuota gratuita de Neon.

### 11. Render Static Site con rewrite `/api/*` para cookies de sesión
- **Fecha:** 2026-12-13
- **Contexto:** En subdominios distintos de `onrender.com`, una cookie `HttpOnly` con `SameSite=Lax` no se enviaría en peticiones `fetch` cross-site entre el Static Site y el Web Service.
- **Decisión:** Publicar el frontend en **Render Static Site** configurando un **rewrite `/api/*`** hacia el **Render Web Service**, conservando cookies `HttpOnly`, `Secure` y `SameSite=Lax` (30 días).
- **Consecuencias:** Mismo origen ante el navegador y protección CSRF básica con `SameSite=Lax` sin requerir dominio propio pago.

### 12. Claves UUID y retención de clientes a 12 meses conservando ventas
- **Fecha:** 2026-12-13
- **Contexto:** El historial de un teléfono debe purgarse a los 12 meses del último apartado (o manualmente), pero las métricas contables de ventas deben permanecer intactas.
- **Decisión:** Usar `clientes.id UUID PRIMARY KEY` con `telefono TEXT UNIQUE CHECK (telefono ~ '^[0-9]{8}$')`, `apartados.cliente_id` con `ON DELETE CASCADE` y `ventas.apartado_id` con `ON DELETE SET NULL`.
- **Consecuencias:** Borrar un cliente limpia sus apartados automáticamente por cascada sin perder ninguna venta ni romper los totales del dashboard.
