# ROPA - Ciber Villa Holanda

Sitio web para mostrar la ropa disponible de Ciber Villa Holanda, permitir apartarla y llevar el control de los apartados. Está pensado para celulares, porque la mayoría de los clientes entra desde el teléfono.

El sistema tiene **dos áreas**, con públicos y permisos distintos:

| Área | Quién la usa | Ruta | Acceso |
|---|---|---|---|
| **Área de clientes** | Cualquier persona | `/` y `/mi-apartado` | Sin cuenta |
| **Panel de la pulpería** | Mamá (administradora) y trabajadores | `/admin` | Con correo y contraseña, cuenta individual por persona |

---

## Parte 1: Para la mamá y los trabajadores

### Qué se puede hacer en el panel

| Acción | Administradora (mamá) | Trabajador |
|---|:---:|:---:|
| Ver apartados activos y vencidos | Sí | Sí |
| Marcar "Recogida" (la prenda pasa a vendida) | Sí | Sí |
| Marcar "No llegó" (libera la prenda y registra el caso) | Sí | Sí |
| Marcar "Anticipo recibido" | Sí | Sí |
| Cancelar un apartado | Sí | Sí |
| Liberar una prenda a mano | Sí | Sí |
| Agregar prendas nuevas | Sí | Sí |
| Editar precio, talla, nombre o foto de una prenda | Sí | No |
| Eliminar una prenda | Sí | No |
| Cambiar el plazo de apartado y si pide anticipo | Sí | No |
| Crear o desactivar cuentas de trabajadores | Sí | No |
| Ver el historial de no-shows por cliente | Sí | No |

La regla general: los trabajadores pueden hacer lo del día a día (atender apartados y registrar llegadas). Lo que afecta precios, configuración o cuentas lo hace solo la mamá.

### Cómo entrar

Hay dos niveles de acceso, para no pedir contraseña en cada cambio de turno:

**1. Dispositivo del turno (una sola vez por dispositivo).** El celular o la tablet de la sala se inicia sesión una vez con la cuenta de **trabajo** del negocio. Esa sesión se queda guardada en el dispositivo y no hace falta volver a escribir la contraseña en cada turno. Solo se vuelve a pedir si se cierra sesión a mano, se borra el historial del navegador o se cambia de dispositivo.

**2. Quién está atendiendo (al empezar el turno, con un toque).** Arriba del panel hay un botón por cada persona del personal (por ejemplo, Kevin, Jonathan, Paola). Al empezar, la persona que atiende toca su nombre. Ese nombre queda visible en grande, como "Atendiendo: Kevin", durante todo el turno, y cada acción queda registrada a ese nombre.

- La **mamá** entra con su correo y contraseña en `[link-del-sitio]/admin` y no usa PIN para las acciones de administración.
- Si alguien empieza a atender y no toca su botón, las acciones quedan a nombre de quien estaba seleccionado antes. Para corregirlo, en el registro de esa reserva se usa **Corregir quién atendió**.
- Como el nombre se cambia con un toque, el registro dice quién estaba seleccionado, no quién físicamente lo tocó. Es un registro de confianza dentro de la familia, no un control de seguridad.

### Uso diario

**Cuando llega un cliente:**
1. Buscar el nombre en "Apartados activos", o el código que dio.
2. Tocar **Recogida**. La prenda pasa a vendida y sale de la lista.

**Cuando no llega:**
1. Esperar a que venza el apartado. El sistema lo marca como "vencido" y libera la prenda.
2. Si el cliente ya no va a venir antes del vencimiento, tocar **No llegó** para liberarla antes.

**Cuando llega el anticipo** (si está activado):
1. Tocar **Anticipo recibido**. El apartado pasa a confirmado.

**Cuando un cliente pide apartar por WhatsApp directamente** (sin usar la app):
1. Agregar el apartado en el panel con **Nuevo apartado manual**, para que quede registrado.
2. Esto evita que la prenda se venda a otra persona sin que el sistema lo sepa.

### Gestión de prendas

- **Agregar:** tocar "Nueva prenda", llenar nombre, talla, precio y subir la foto. Se publica al guardar.
- **Cambiar estado:** en la lista de prendas, tocar la prenda y elegir disponible, apartada o vendida.
- **Editar:** solo la administradora. Si un trabajador necesita un cambio, lo pide a la mamá.

### Gestión de trabajadores (solo administradora)

- **Agregar trabajador:** en "Personal", escribir su nombre. Aparece como botón arriba del panel. No necesita correo ni contraseña propia.
- **Quitar del panel:** desactivar su botón. El historial de lo que hizo se conserva.
- **Quitar acceso:** tocar "Desactivar". La cuenta deja de funcionar, pero el historial de apartados que hizo se conserva.

### Historial y no-shows (solo administradora)

En "Clientes", cada teléfono muestra cuántos apartados hizo, cuántos llegó a recoger y cuántos no llegó. Sirve para decidir si pedir anticipo a alguien en particular.

Esta información es sensible. No compartir capturas de pantalla de esa sección.

### Configurar WhatsApp Business (una sola vez, la mamá)

En la app de WhatsApp Business del número 8635-2230:

1. **Mensaje de bienvenida:** configurarlo para que indique que las preguntas se hacen desde el menú del sitio, y que el número es para consultas sobre la ropa.
2. **Respuestas rápidas:** crear respuestas para las cinco preguntas del menú, para contestar más rápido.
3. **Mensaje de ausencia:** activarlo para los horarios en que nadie atiende.
4. **Bloquear y reportar:** los trabajadores deben saber cómo bloquear un número y reportarlo desde WhatsApp, por si alguien escribe insultos.

Los trabajadores tienen acceso al mismo número. No compartan la contraseña de la app del negocio; cada uno usa su propio WhatsApp.

### Si algo no funciona

- Revisar primero que haya internet en el local.
- Recargar la página.
- Si el problema sigue, avisar al desarrollador con una captura de pantalla.

---

## Parte 2: Para los clientes

### Cómo ver la ropa

1. Entrar al link de la pulpería.
2. Ver las prendas con foto, talla, precio y si están disponibles.
3. Usar el buscador o los filtros de talla. Las prendas vendidas no aparecen.

### Cómo apartar una prenda

1. Tocar **Quiero apartar** en la prenda que te interesa.
2. Escribir tu nombre y tu teléfono.
3. Leer el aviso: la prenda queda guardada por **[X] horas**. Si no llegás antes, se libera para otra persona.
4. Tocar **Confirmar apartado**. Te damos un código, por ejemplo `AP-4821`.
5. Si querés, tocá **Enviar por WhatsApp** para avisarle a la pulpería. Así también nos llega el mensaje con el código.

**Importante:** guardá tu código. Con él podés revisar el estado de tu apartado.

### Cómo revisar tu apartado

1. Entrar a `[link-del-sitio]/mi-apartado`.
2. Escribir tu código y tu teléfono.
3. Ver si el apartado está activo, cuándo vence o si ya fue recogido.

### Pagar y recoger

- El pago es en **efectivo al recoger**, en la pulpería.
- Si la pulpería te pide un **anticipo**, lo vas a ver en el apartado. Se paga por transferencia o depósito, según lo que indique la pulpería, y se confirma en el sitio.
- **No hacemos envíos a domicilio.** Todo se recoge en el local.

### Qué pasa si no llegás a tiempo

- El apartado vence y la prenda vuelve a estar disponible para otra persona.
- Si te interesa todavía, podés volver a apartarla mientras esté disponible. Si ya no está, no tenemos forma de garantizarla.
- Si pagaste anticipo y no podés venir, avisá por WhatsApp. Se puede acordar otra fecha, según disponibilidad.

### Botón de ayuda por WhatsApp

Siempre visible en la parte de abajo de la pantalla, con el texto **"¿Tenés una pregunta?"**. Al tocarlo se abre un menú con preguntas frecuentes, y no hay campo para escribir texto libre:

- ¿Cuánto cuesta una prenda?
- ¿Tienen esta prenda en otra talla?
- ¿Cómo funciona el apartado?
- ¿Cómo recojo mi apartado?
- ¿A qué hora abren?

Al elegir una opción, se abre WhatsApp con ese texto ya escrito, dirigido al número de Ciber Villa Holanda (8635-2230). La persona puede enviarlo tal cual o editarlo antes de enviarlo.

**Límite real:** esto evita mensajes insultantes desde el sitio, pero no puede impedir que alguien escriba directamente al número por WhatsApp, ni que edite el texto antes de enviarlo. Por eso el sistema también incluye lo que se configura en WhatsApp Business (ver "Configurar WhatsApp Business" en la Parte 1). Si alguien insulta, se puede bloquear o reportar desde WhatsApp.

### Tus datos

Guardamos solo tu nombre, tu teléfono y la prenda que apartaste, para coordinar tu apartado. No pedimos datos de tarjetas ni de cuentas bancarias en el sitio.

---

## Decisiones técnicas

| Parte | Tecnología | Motivo |
|---|---|---|
| Interfaz | React 18 + TypeScript + Vite | Componentes separados, tipos que evitan errores |
| Estilos | CSS Modules + variables CSS | Sin dependencias extra, diseño responsivo con CSS Grid |
| Base de datos y autenticación | Supabase (Postgres + Auth) | Plan gratuito suficiente; apartados compartidos sin backend propio |
| Hosting | GitHub Pages (frontend) | Gratis |
| Pruebas | Vitest + Testing Library | Validaciones y lógica de apartados |

La clave pública de Supabase va en el frontend. La seguridad está en las reglas de acceso de la base de datos (RLS), no en esconder claves.

## Roles y permisos (en la base de datos)

Tabla `personal` con los campos `id`, `nombre`, `rol` (`administradora` o `trabajador`) y `activo`.

Dos tipos de sesión:
- **Cuenta de la administradora:** correo y contraseña de Supabase Auth.
- **Cuenta de trabajo del dispositivo:** una sola cuenta de Supabase Auth con rol de trabajador. Es la que queda iniciada en el celular o tablet del turno. Sus permisos son los de trabajador, sin importar quién la use.

Cada acción (marcar recogida, no llegó, anticipo, etc.) guarda `realizado_por` con la persona seleccionada en ese momento, y `corregido_por` si después se corrige con **Corregir quién atendió**.

Las reglas de acceso (RLS) funcionan así:

- **Anónimo (clientes):**
  - puede leer prendas con estado `disponible` o `apartada`, sin ver las `vendida`;
  - puede llamar la función `crear_apartado`;
  - puede consultar un apartado solo con código **y** teléfono (función `consultar_apartado`);
  - no puede leer teléfonos ni nombres de otros clientes.
- **Trabajador activo:** puede leer y cambiar apartados y estados de prendas.
- **Administradora:** todo lo anterior, más editar prendas, configuración, personal y el historial de clientes.
- **Cuenta desactivada:** no puede hacer nada, aunque tenga contraseña.

Los permisos de trabajador se controlan en la base de datos, no solo en la pantalla. Así, aunque alguien modifique el código del navegador, no puede editar precios.

## Flujo técnico del apartado

1. El cliente llena nombre y teléfono y acepta el aviso del plazo.
2. Se llama a `crear_apartado(prenda_id, nombre, telefono)`. La función, dentro de una transacción:
   - verifica que la prenda siga `disponible`;
   - la marca `apartada`;
   - crea la reserva `pendiente` con `vence_en` = ahora + plazo configurado;
   - devuelve el código.
3. Si está activado el anticipo, la reserva queda `pendiente` hasta que un trabajador marque `anticipo_recibido`.
4. Cada 15 minutos, `liberar_vencidas()` (con `pg_cron`) marca como `vencida` las reservas pendientes que ya pasaron su plazo y libera la prenda.
5. Un trabajador marca `recogida` (prenda `vendida`) o `no_llego` (prenda `disponible`).

Estados de reserva: `pendiente`, `confirmada` (anticipo recibido), `recogida`, `vencida`, `no_llego`, `cancelada`.

## Estructura del proyecto

```
pulperia-catalogo/
├── index.html
├── package.json
├── vite.config.ts
├── .env.example
├── supabase/
│   └── migrations/
│       ├── 001_esquema.sql        # tablas
│       ├── 002_funciones.sql      # crear_apartado, consultar_apartado, liberar_vencidas
│       └── 003_rls.sql            # reglas de acceso por rol
├── src/
│   ├── main.tsx
│   ├── App.tsx                    # rutas: públicas y /admin
│   ├── types/index.ts
│   ├── lib/
│   │   ├── supabase.ts
│   │   ├── whatsapp.ts
│   │   ├── validaciones.ts
│   │   └── formato.ts
│   ├── features/
│   │   ├── catalogo/              # área de clientes: ver y filtrar prendas
│   │   ├── apartar/               # área de clientes: formulario y confirmación
│   │   ├── mi-apartado/           # área de clientes: consultar con código
│   ├── ayuda/                 # área de clientes: botón de WhatsApp con preguntas predefinidas (AyudaWhatsapp.tsx, preguntas.ts)
│   │   └── admin/                 # panel de la mamá y trabajadores
│   │       ├── AdminPage.tsx
│   │       ├── LoginAdmin.tsx
│   │       ├── ApartadosTabla.tsx
│   │       ├── PrendasTabla.tsx
│   │       ├── PersonalTabla.tsx  # solo administradora
│   │       ├── ClientesHistorial.tsx  # solo administradora
│   │       └── useRol.ts          # oculta opciones según el rol
│   ├── components/
│   └── styles/
└── tests/
```

## Responsive

- Diseño mobile first, probado primero en 360 px de ancho.
- Breakpoints en 768 px y 1024 px.
- El catálogo usa CSS Grid: 2 columnas en celular, más en pantallas grandes.
- En el panel, las tablas se muestran como tarjetas en celular.
- Botones de mínimo 44 px para tocarlos con facilidad.

## Configuración

1. Crear un proyecto en Supabase (plan gratuito).
2. Ejecutar las migraciones en orden (001, 002, 003) en el editor SQL.
3. En Authentication, crear dos cuentas: la de la administradora (correo y contraseña) y la de trabajo del dispositivo (correo y contraseña propios del negocio, con rol trabajador). Después, registrar a cada persona del personal en la tabla `personal` con su nombre y PIN.
4. Copiar `.env.example` a `.env`:

```
VITE_SUPABASE_URL=https://xxxx.supabase.co
VITE_SUPABASE_ANON_KEY=eyJ...
VITE_WHATSAPP_NUMERO=50586352230
VITE_NOMBRE_NEGOCIO=ROPA - Ciber Villa Holanda
VITE_HORAS_APARTADO=4
VITE_ANTICIPO_REQUERIDO=false
```

5. Comandos:

```bash
npm install
npm run dev     # http://localhost:5173
npm run test
npm run build   # genera dist/
```

## Publicar

- **Frontend:** `npm run build` y publicar `dist/` en GitHub Pages. Configurar `base` en `vite.config.ts` con el nombre del repositorio.
- **Base de datos:** ya está en Supabase.

## Privacidad

- Solo se guarda lo necesario: nombre, teléfono, prenda, fechas y estado del apartado.
- El formulario de apartado muestra: "Guardamos tu nombre y teléfono solo para coordinar tu apartado".
- Propuesta: borrar reservas con más de 90 días.
- Revisar la Ley 787 de protección de datos personales de Nicaragua antes de publicar.

## Limitaciones conocidas

- Ningún sistema garantiza que el cliente llegue. El anticipo y el registro reducen el problema, no lo eliminan.
- El vencimiento depende de que la función programada corra. Si hay un fallo, la mamá o un trabajador puede liberar la prenda a mano.
- Los apartados que se hacen por WhatsApp sin pasar por la app solo quedan registrados si alguien los agrega manualmente.
- Sin internet no se pueden crear ni consultar apartados.

## Próximos pasos

1. Montar la base de datos y el catálogo con 10 a 15 prendas reales.
2. Crear las cuentas de la mamá y de los trabajadores.
3. Probar dos semanas sin anticipo y registrar llegadas y no-shows.
4. Activar el anticipo dos semanas y comparar.
# Clothes-Store
