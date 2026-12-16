# Revisión Inicial del Repositorio

**Fecha:** 2026-12-13  
**Fuente de verdad:** `PROMPT_PULPERIA_CIBER_VILLA_HOLANDA.md`  
**Estado base revisado:** `origin/main` (`45f65a3`) junto con los commits locales descartados de Supabase (`66a20da` y `c56f89a`).

---

## Estado de avance del desarrollo

**Actualizado:** 2026-12-15
**Fase actual:** Fase 7 completada; pendientes solo despliegue externo y prueba manual en producción.

| Fase | Rama | Contenido | Estado |
|---|---|---|---|
| 0 | `docs/revision-inicial` | Auditoría inicial, `DECISIONS.md` y plan de fases | Completada y empujada |
| 1 | `chore/repo-estructura` | `.gitignore`, `.env.example`, Docker Compose y esqueletos | Completada y empujada |
| 2 | `feat/db-migraciones` | Modelos SQLAlchemy, migración Alembic y datos semilla | Completada y empujada |
| 3 | `feat/auth-admin` | Login, sesiones, recuperación por Gmail, límites y CLI | Completada y empujada |
| 4 | `feat/catalogo-publico` | API pública, vencimiento transaccional, catálogo y FAQ | Completada y empujada |
| 5 | `feat/admin-apartados-clientes` | Horarios, apartados con bloqueo, clientes, retención y panel | Completada y empujada |
| 6 | `feat/ventas-dashboard-config` | Ventas, anulaciones, dashboard, calendario y configuración editable | Completada |
| 7 | `docs/readme-deploy` | README completo, pruebas manuales y etiqueta `v0.1.0` | Completada |

### Qué quedó funcionando en la Fase 5

- **Horarios:** `servicios/horarios.py` limita el vencimiento al cierre del mismo día en `America/Managua`; fuera del horario, el apartado inicia en la próxima apertura.
- **Apartados:** creación, extensión, anticipo y cierre como `cancelada`/`no_llego`; la prenda se bloquea con `SELECT ... FOR UPDATE` y se libera al vencer o cerrarse.
- **Clientes:** historial por teléfono con conteos de recogidos, vencidos y no llegados; alerta desde dos incumplimientos; marca manual de `requiere_anticipo`; notas internas; borrado manual.
- **Retención:** los teléfonos con último apartado de más de 12 meses se eliminan al atender una ruta administrativa; las ventas se conservan con `apartado_id` en nulo.
- **Panel:** login, recuperación y restablecimiento de contraseña; buscador de prendas por código o nombre; creación y gestión de apartados; ficha de cliente; navegación inferior en celular y lateral en computadora.
- **Pruebas:** 64 pruebas de backend contra PostgreSQL real, 18 pruebas de frontend y `npm run build` correcto.

---

## Inventario encontrado en el repositorio

Al iniciar la revisión existían los siguientes archivos y estructuras:
- `README.md` (304 líneas): documentación del diseño anterior con React + Vite + Supabase (Postgres, Auth, RLS, Storage, `pg_cron`), GitHub Pages, turnos con dispositivo compartido, formulario web con teléfono y botón flotante de WhatsApp.
- `DECISIONS.md` (87 líneas): decisiones de la sesión anterior (2026-12-10) orientadas a Supabase, Cloudflare Pages/Vercel, PIN de 4 dígitos por trabajador y plazo de apartado de 24 horas.
- `.gitignore` (0 bytes, vacío).
- Commits locales no empujados en `main` (`66a20da` y `c56f89a`): contenían `supabase/migrations/001_esquema.sql`, `supabase/migrations/002_rls.sql` y `supabase/seed.sql` (reseteados al volver `main` a `origin/main` `45f65a3`).
- Sin código de `backend/`, `frontend/`, `docker-compose.yml`, migraciones Alembic ni tests todavía.

---

## 1. Qué se conserva

| Elemento | Motivo |
|---|---|
| **Identidad del negocio y operación física** | Pulpería Ciber Villa Holanda (Masaya, Nicaragua), teléfono WhatsApp `50586352230`, venta de ropa en sala del local, pago en efectivo al recoger, sin envíos a domicilio ni comprobantes, montos en enteros de córdobas (`C$`). Coincide con la Sección 1 del prompt. |
| **Stack base del frontend** | React + TypeScript + Vite, CSS Modules + variables CSS, Vitest + Testing Library y diseño *mobile-first* desde `360px` con botones de al menos `44px` de alto. Coincide con las Secciones 2, 7 y 8. |
| **Principio de privacidad pública** | Prohibición estricta de exponer teléfonos, nombres de clientes o IP en respuestas públicas, y revisión de la Ley 787 de Nicaragua antes de publicar. Coincide con las Secciones 5.1, 6 y 9. |
| **Control de versiones en GitHub** | Uso de GitHub con `.env.example`, `.gitignore` y prohibición de subir datos reales, teléfonos o secretos. Coincide con las Secciones 2 y 10. |

---

## 2. Qué se modifica

| Elemento | Cambio a realizar | Motivo |
|---|---|---|
| **`DECISIONS.md`** | Reescribir en formato corto (`fecha`, `contexto`, `decisión`, `consecuencias`) incorporando FastAPI, Neon Postgres sin RLS, almacenamiento de fotos en Neon (`bytea`), rewrite `/api/*` en Render, cálculo horario sin cron, una sola cuenta administradora y retención a 12 meses. | Alinear las decisiones arquitectónicas con la Sección 9 del prompt y las definiciones técnicas confirmadas. |
| **`README.md`** | Reescribir por completo cubriendo los 11 puntos de la Sección 9 (guía administradora, guía clientes, arquitectura gratuita Render/Neon/Gmail, reglas de negocio, Docker Compose, despliegue, `.env`, limitaciones del plan gratuito, privacidad y guía de `git revert`). | El `README.md` actual describe Supabase, GitHub Pages, `/mi-apartado` y turnos de trabajadores, todo incompatible con la fuente de verdad. |
| **`.gitignore`** | Agregar reglas estándar para Python (`__pycache__`, `.venv`), Node/Vite (`node_modules`, `dist`), `.env` y artefactos locales. | Actualmente está vacío (0 bytes); es necesario antes de crear `backend/` y `frontend/`. |
| **Flujo de trabajo en Git** | Resetear `main` local a `origin/main` (`45f65a3`) y trabajar exclusivamente en ramas por cambio (`docs/...`, `chore/...`, `feat/...`) con commits atómicos convencionales y PRs hacia `main`. | La Sección 10 prohíbe trabajar directo en `main` y exige commits atómicos con pruebas en verde. |
| **Regla de apartado y anticipo** | Pasar el plazo por defecto a `4` horas dentro del horario de atención (sin pasar del cierre del día en que empieza a correr), y hacer que el anticipo sea marcado manualmente por la administradora por cliente (o interruptor general), dejando `pendiente` vs `confirmada` sin mostrar cuentas bancarias en web. | Ajustado a las Secciones 5.4, 5.5 y 12 del prompt. |

---

## 3. Qué se elimina

| Elemento | Motivo de eliminación |
|---|---|
| **Artefactos de Supabase (`supabase/`, RLS, `pg_cron`, Supabase Auth, Supabase Storage)** | La Sección 2 y la Sección 11 prohíben explícitamente Supabase y RLS. Se reemplazan por FastAPI + SQLAlchemy 2.x + Alembic + Neon Postgres + cookies `HttpOnly` con `argon2-cffi` + vencimiento transaccional dentro de la API. |
| **Roles múltiples, trabajadores y dispositivo de turno** | La Sección 1, 6 y 11 indican una sola cuenta administradora con correo/contraseña y prohíben roles, turnos, PIN de 4 dígitos, `realizado_por`, `corregido_por` y cuenta compartida de dispositivo. |
| **Formulario público de apartado con teléfono, ruta `/mi-apartado` y códigos `AP-XXXX`** | La Sección 5.2 y 11 prohíben pedir teléfono o nombre en la web pública. Se reemplazan por botón **"Pedir por WhatsApp"** con código `CVH-XXXX` y registro anónimo de evento `pedir_whatsapp`. |
| **Botón flotante "¿Tenés una pregunta?"** | Reemplazado por la sección acordeón **"Preguntas frecuentes"** alimentada desde la tabla `faq` (Sección 5.3). |
| **Límite automático de 5 apartados por teléfono y bloqueo automático** | La Sección 5.5 y 11 establecen que el historial genera una alerta visual desde 2 `vencida` o `no_llego`, pero **nunca** bloquea automáticamente la creación de un apartado. |
| **Hosting en GitHub Pages, Cloudflare Pages o Vercel** | La Sección 2 y 12 fijan **Render Static Site** (frontend con rewrite `/api/*`) y **Render Web Service gratuito** (backend FastAPI). |
| **Plazo de 24 h y retención a 90 días** | Reemplazados por `apartado_horas = 4` (solo minutos en horario de atención del día en que inicia) y borrado automático de datos de teléfono a los **12 meses** del último apartado conservando `ventas` (`apartado_id = NULL`). |

---

## Plan de ramas y commits atómicos para la construcción

1. **Rama actual `docs/revision-inicial` (Fase 0):**
   - `docs(audit): add initial repository revision report` (`docs/REVISION_INICIAL.md`)
   - `docs(decisions): align DECISIONS.md to FastAPI, Neon, and Render stack` (`DECISIONS.md`)
   - **Detención para confirmación antes de pasar a código.**
2. **`chore/repo-estructura` (Fase 1):** `.gitignore`, `.env.example`, `docker-compose.yml`, esqueleto `backend/` y esqueleto `frontend/` (3 commits).
3. **`feat/db-migraciones` (Fase 2):** modelos SQLAlchemy 2.x (incluyendo `foto_data` en `prendas`, `clientes` UUID + `ON DELETE CASCADE`/`SET NULL`), migración inicial Alembic, configuración inicial y las 9 FAQ semilla (2 commits).
4. **`feat/auth-admin` (Fase 3):** login/logout con `argon2-cffi`, cookies `HttpOnly`, recuperación de contraseña por Gmail SMTP, `slowapi` y pruebas `pytest` (3 commits).
5. **`feat/catalogo-publico` (Fase 4):** API pública (`/api/publico/*`), vencimiento transaccional al leer/escribir, frontend `catalogo/` + `faq/` responsive y pruebas `pytest` + `Vitest` (3 commits).
6. **`feat/admin-apartados-clientes` (Fase 5):** servicio `horarios.py` (`America/Managua`), `apartados.py` (`SELECT ... FOR UPDATE`), `clientes.py` (alertas y retención 12 meses), panel admin y pruebas de integración en Docker (5 commits).
7. **`feat/ventas-dashboard-config` (Fase 6):** ventas/anulaciones, métricas SQL de dashboard y calendario móvil, configuración editable con historial, gestión de FAQ y pruebas (4 commits).
8. **`docs/readme-deploy` (Fase 7):** `README.md` completo según Sección 9, pruebas manuales documentadas y etiqueta `v0.1.0` (1 commit).
