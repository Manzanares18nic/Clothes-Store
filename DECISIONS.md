# DECISIONS - ROPA (Ciber Villa Holanda / Clothes-Store)

Registro de decisiones técnicas, de arquitectura y de negocio tomadas durante la sesión de alineación del **2026-12-10** (zona horaria local `-06:00`).

---

## 1. Alcance de la sesión

- **2026-12-10 21:42:43 -06:00 — Enfoque inicial:** Se definió alinear y documentar todas las decisiones técnicas y de diseño antes de escribir el código de la aplicación.

---

## 2. Stack y alojamiento (Hosting)

El stack base definido en [README.md](README.md) se mantiene (React 18 + TypeScript + Vite, CSS Modules con variables CSS, Supabase con Postgres + Auth + RLS + Storage + `pg_cron`, Vitest + Testing Library), con el siguiente ajuste de despliegue:

- **2026-12-10 22:05:51 -06:00 — Proveedor de hosting del frontend:** Se descarta GitHub Pages y se elige **Cloudflare Pages o Vercel** (plan gratuito).
  - **Motivo:** Vite compila archivos estáticos (`dist/`) que se comunican directamente por HTTPS con la API de Supabase sin servidor propio; Cloudflare Pages y Vercel permiten rutas limpias (`/`, `/mi-apartado`, `/admin`) con `BrowserRouter` de forma nativa, sin depender de subcarpeta `/Clothes-Store/` ni del fallback `404.html`.

---

## 3. Autenticación, roles y personal

- **2026-12-10 21:44:42 -06:00 — Modelo de acceso de trabajadores:** Se resuelve la contradicción del `README.md`. Se usará **una cuenta compartida de dispositivo** en Supabase Auth (para la tablet o celular del turno) combinada con un **PIN numérico corto por trabajador**. La administradora (mamá) mantiene su cuenta individual con correo y contraseña en Supabase Auth sin necesidad de PIN.
- **2026-12-10 21:46:11 -06:00 — Regla del PIN de trabajadores:** **PIN de 4 dígitos** solicitado **únicamente al seleccionar o cambiar quién atiende el turno** arriba del panel `/admin`.
  - El PIN se verifica mediante una función RPC en Supabase (sin exponer los PINs en texto plano en consultas del cliente).
  - Desactivar a un trabajador (`activo = false`) impide seleccionarlo o validar su PIN, conservando intacto el historial (`realizado_por` / `corregido_por`).

---

## 4. Modelo de datos propuesto

Basado en [README.md](README.md) y ajustado con las decisiones de esta sesión:

1. **`personal`**
   - `id`, `nombre`, `rol` (`administradora` | `trabajador`), `activo`, `pin_hash` (para trabajadores), referencia opcional al usuario Auth de la administradora.
2. **`prendas`**
   - `id`, `nombre`, `talla` (predefinida o personalizada), `precio` (entero en Córdobas `C$`), `foto_url` (1 foto principal en Supabase Storage), `estado` (`disponible` | `apartada` | `vendida`), `creado_en`, `actualizado_en`. Sin campo de categoría obligatorio.
3. **`clientes`** (historial por teléfono normalizado)
   - `telefono` (8 dígitos nicaragüenses normalizados, clave única), estadísticas/contadores (`total_apartados`, `recogidas`, `no_shows`), `requiere_anticipo` (flag por cliente).
4. **`apartados`** (reservas)
   - `id`, `codigo` (ej. `AP-XXXX`), `prenda_id`, `cliente_nombre`, `cliente_telefono`, `estado` (`pendiente` | `confirmada` | `recogida` | `vencida` | `no_llego` | `cancelada`), `vence_en`, `requiere_anticipo`, `origen` (`web` | `manual`), `realizado_por`, `corregido_por`, `anonimizado_en`, `creado_en`.
5. **`configuracion`**
   - `plazo_horas` (default `24`), `limite_apartados_activos` (default `5`), `anticipo_global_activo` (boolean), más configuración de anticipo administrable desde `/admin`.

---

## 5. Reglas de negocio

### Catálogo, tallas, precios y fotos
- **2026-12-10 21:46:49 -06:00 — Fotos de prendas:** **1 foto principal por prenda**, subida a **Supabase Storage** con **compresión automática en el navegador** antes de subir (optimizado para celulares).
- **2026-12-10 21:47:19 -06:00 — Tallas y categorías:** Selector de tallas con **opciones predefinidas (`XS`, `S`, `M`, `L`, `XL`, `Única`) + opción de talla personalizada** (ej. `32`, `Niño 8`), **sin categoría obligatoria**.
- **2026-12-10 21:57:28 -06:00 — Visibilidad de prendas apartadas en el catálogo:** Mostrar primero las prendas **`disponibles`** y al final/atenuadas las **`apartadas`** con etiqueta visible **"Apartada"** (incluyendo un filtro opcional para ocultarlas). Las prendas **`vendidas`** nunca se muestran al público.
- **2026-12-10 21:57:55 -06:00 — Moneda y formato de teléfono:**
  - Precios en **Córdobas (`C$`) sin decimales**.
  - Teléfonos en formato **nicaragüense de 8 dígitos**, normalizando automáticamente espacios, guiones y prefijo `+505` antes de guardar o consultar (clave para `/mi-apartado`, límite por teléfono y el historial de clientes).

### Flujo de apartados, plazo, liberación y límite por teléfono
- **2026-12-10 21:49:25 -06:00 — Plazo de apartado de 24 horas:** Se establece **24 horas** como plazo inicial por defecto (regla actual del negocio, ajustable luego en `/admin` si desean probar plazos más cortos).
- **2026-12-10 21:50:51 -06:00 — Liberación automática de apartados vencidos:** Estrategia **combinada**:
  1. Limpieza/validación automática **al instante** cada vez que un cliente o trabajador consulta el catálogo, revisa `/mi-apartado` o intenta crear un apartado sobre una prenda vencida.
  2. Tarea programada en Supabase (`pg_cron`) ejecutándose **cada 15 minutos** para mantener actualizada la base de datos en segundo plano.
- **2026-12-10 21:54:09 -06:00 — Flujo web y múltiples prendas:** Se mantiene el **formulario web** (nombre + teléfono) que crea el apartado en Supabase y genera un código `AP-XXXX` por prenda, con botón opcional de **Enviar por WhatsApp** al confirmar. Si un cliente quiere varias prendas, puede apartar más de una dentro del límite activo permitido.
- **2026-12-10 22:02:44 -06:00 — Límite por teléfono:** Máximo **5 apartados activos simultáneos por número de teléfono** por defecto (configurable por la administradora desde `/admin`).

### Configuración dinámica, anticipo y apartados manuales
- **2026-12-10 21:48:06 -06:00 — Configuración dinámica y anticipo por cliente:** El plazo en horas y el interruptor global de anticipo viven en la tabla **`configuracion`** de Supabase (editables en `/admin`), complementados con un **flag opcional por cliente** en el historial de clientes para exigir anticipo a teléfonos con *no-shows*.
- **2026-12-10 21:57:02 -06:00 — Visualización del anticipo en la web:** **No mostrar cuentas bancarias en el sitio web.** Cuando el apartado requiera anticipo, solo se mostrará el aviso **"Requiere anticipo"** indicando al cliente que coordine el pago por WhatsApp con el negocio.
- **2026-12-10 22:02:12 -06:00 — Apartados manuales (`/admin`):** Al registrar un **"Nuevo apartado manual"** (clientes por WhatsApp o en persona), **nombre y teléfono serán obligatorios siempre**, igual que en el formulario web, para que todo apartado quede vinculado al historial de clientes.

### Privacidad y retención de datos
- **2026-12-10 22:03:12 -06:00 — Retención a 90 días:** **Anonimizar automáticamente** el nombre y teléfono de apartados finalizados con más de 90 días, conservando las estadísticas agregadas, además de incluir un **botón de limpieza manual en `/admin`**. Sujeto a revisión final de la Ley 787 de Nicaragua antes de publicar.

---

## 6. Decisiones que siguen abiertas

Las siguientes definiciones quedan pendientes para resolver antes o durante la fase de implementación:

1. **Proveedor de hosting definitivo:** Elegir entre **Cloudflare Pages** o **Vercel** al momento de configurar el repositorio y el despliegue continuo.
2. **Detalle operativo del anticipo:** Definir si en `configuracion` (para uso interno del panel o mensajes sugeridos de WhatsApp) se registrará un monto fijo o porcentaje sugerido de anticipo, y cuál será el plazo de espera para confirmar el pago antes de liberar la prenda.
3. **Excepción al límite en apartados manuales:** Definir si al crear un "Nuevo apartado manual" en `/admin` el trabajador podrá superar el límite de 5 apartados activos para ese teléfono o si aplicará la misma restricción que en la web.
4. **Gestión de PIN y vínculo Auth de administradora:** Definir cómo la administradora asigna/restablece el PIN de 4 dígitos de cada trabajador desde `/admin` y cómo se vincula `auth.uid()` de la administradora con su registro en `personal`.
5. **Políticas de Supabase Storage:** Definir tamaño máximo de archivo tras compresión, formatos permitidos (ej. `image/webp`, `image/jpeg`) y si al eliminar una prenda se borra también su imagen del bucket.
6. **Revisión legal y actualización del README:**
   - Revisar la **Ley 787 de protección de datos personales de Nicaragua** antes de publicar en producción.
   - Actualizar [README.md](README.md) para reflejar estas decisiones (hosting en Cloudflare Pages/Vercel, PIN de 4 dígitos en cambio de turno, plazo de 24 h por defecto, límite de 5 apartados, no mostrar cuentas bancarias en web, apartado manual con teléfono obligatorio y corregir el nombre del proyecto `pulperia-catalogo/` y la línea final `# Clothes-Store`).
