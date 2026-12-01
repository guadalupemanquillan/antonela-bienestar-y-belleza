# UI Wireframes (panel de Antonela, mobile-first)

> Se diseña primero para un celular de 360 a 430 px de ancho, con el pulgar. En la compu se ve igual, centrado. Se construye en IT-7.

## Navigation Structure

- **Barra de abajo fija** con 6 botones (ícono + palabra): **Inicio · Estética · Chat · Aprobar · Agenda · Clientas**.
  - "Estética" (UJ-15): la estética virtual con los agentes por sala; al tocar uno se abre su ficha (qué hace, lo que nunca hace, lo que hizo hoy).
  - "Aprobar" muestra un numerito con cuántos mensajes esperan su OK.
- **"Más"** (arriba a la derecha, en Inicio): Servicios y precios · Pautas · Horario · Claves · Actividad · Salir.
- El panel vive en `/panel` (la dirección principal `/` es la página web pública). Rutas internas del panel: `/chat`, `/aprobar`, `/agenda`, `/clientas`, `/clientas/:id`, `/mas/servicios`, `/mas/pautas`, `/mas/horario`, `/mas/claves`, `/mas/actividad`.
- Textos de vos, cortos, sin palabras técnicas. Botones de al menos 44 px de alto. Modo claro y oscuro.

## Screens

```
Page: Entrar
Route: /login
Auth: public
Layout:
  - Nombre de la estética arriba
  - Usuario, contraseña, botón "Entrar" (ancho completo)
States:
  - Error: "Usuario o contraseña incorrectos" (sin decir cuál)
```

```
Page: Inicio
Route: /
Auth: required
Layout:
  - Saludo + fecha de hoy
  - Tarjeta "Para aprobar": N mensajes → botón "Ver"
  - Tarjeta "Mañana": N turnos · quién no confirmó (nombres)
  - Tarjeta "Señas pendientes": N
  - Tarjeta "Consultas de hoy": N
Actions:
  - Tocar una tarjeta lleva a su pantalla
States:
  - Empty: "Todo tranquilo por ahora. No hay nada para aprobar."
  - Error: "No pude cargar el resumen. Probá de nuevo." + botón "Reintentar"
```

```
Page: Chat con el Orquestador
Route: /chat
Auth: required
Layout:
  - Mensajes tipo WhatsApp (los de ella a la derecha)
  - Abajo: caja de texto + botón enviar
  - Arriba de la caja, botones rápidos: "Reporte", "Turnos de mañana", "Quién no confirmó"
  - Cada respuesta dice a quién se lo pasó ("Se lo pasé a: Agenda")
States:
  - Empty: "Escribime lo que necesites. Por ejemplo: ¿qué turnos tengo mañana?"
  - Error: "Algo falló y no pude resolverlo. No se perdió nada."
```

```
Page: Aprobar
Route: /aprobar
Auth: required
Layout:
  - Una tarjeta por mensaje: para quién, qué agente lo escribió, el texto
  - En cada tarjeta 3 botones: "Aprobar" · "Corregir" · "Descartar"
  - "Corregir" abre el texto para editar y después "Aprobar así"
States:
  - Empty: "No hay mensajes esperando tu OK."
  - Error: "No pude guardar tu decisión. Probá de nuevo." (la tarjeta queda)
```

```
Page: Agenda
Route: /agenda
Auth: required
Layout:
  - Selector de día arriba (hoy, mañana, flechas)
  - Lista por hora: clienta, servicio, estado (color + palabra), seña (pendiente / recibida), si confirmó
  - Al tocar un turno: "Confirmar" · "Mover" · "Cancelar" · "No vino" · "Llegó la seña"
States:
  - Empty: "Ese día no tenés turnos."
  - Error: "No pude cargar la agenda. Probá de nuevo."
Nota: estos botones solo los ve Antonela. Los agentes nunca cambian un turno.
```

```
Page: Clientas
Route: /clientas
Auth: required
Layout:
  - Buscador arriba (nombre o teléfono)
  - Lista: nombre, teléfono, última visita
  - Botón flotante "+" (cargar una) y "Importar contactos del celu"
States:
  - Empty: "Todavía no cargaste clientas. Podés importar los contactos de tu celu."
  - Error: "Ya tenés una clienta con ese teléfono."
```

```
Page: Ficha de la clienta
Route: /clientas/:id
Auth: required
Layout:
  - Datos (nombre, teléfono, origen) con botón "Editar"
  - Ficha: tratamientos y notas (campos PENDIENTES de la pregunta 5; nada de salud por ahora)
  - Sus turnos (próximos y pasados)
States:
  - Empty: "Todavía no tiene turnos ni notas."
```

```
Page: Servicios y precios / Pautas / Horario
Route: /mas/servicios, /mas/pautas, /mas/horario
Auth: required
Layout:
  - Lista editable; cada fila con botón "Editar"
  - Servicios: nombre, precio, duración, packs (4 u 8 sesiones, % de descuento), activo sí/no
  - Pautas: seña, cancelaciones, cambios, llegadas tarde (texto de ella)
States:
  - Empty: "Cargá tus precios y pautas: los agentes solo dicen lo que está acá."
```

```
Page: Claves
Route: /mas/claves
Auth: required
Layout:
  - Lista de claves (IA, Supabase, WhatsApp) con "cargada" o "falta"; nunca se muestra el valor
  - Botón "Cargar" o "Cambiar"
```

```
Page: Actividad
Route: /mas/actividad
Auth: required
Layout:
  - Lista: cuándo, quién (agente o Antonela), qué hizo
States:
  - Empty: "Todavía no hay actividad."
```

## Página web pública (UJ-8)

```
Page: Web de Antonela
Route: /
Auth: public
Layout (de arriba a abajo, mobile-first; en compu la portada va en dos columnas):
  - Barra fija: logo + "Antonela" + botón "Pedí tu turno" (barra de progreso arriba)
  - Portada: logo con anillo de texto que gira, luces suaves en movimiento, destellos, título que aparece palabra por palabra,
    frase escrita a mano "Cuidar tu cuerpo también es bienestar", botones, cartel en vivo "Abierto ahora / Cerrado · abrimos..."
  - Cinta con los equipos (corre sola)
  - Tratamientos (4 tarjetas del folleto, borde animado, "Ver más" con zonas)
  - Cómo trabajamos (evaluación → protocolo → seguimiento → reevaluación; la línea se llena al bajar)
  - Zonas (selector Rostro / Cuerpo)
  - Nuestros equipos (8, recortados de la lámina)
  - Precios y packs (en vivo desde la base)
  - Gift card (se da vuelta al tocarla)
  - Antes de reservar (pautas, en vivo)
  - Visitanos (dirección, cómo llegar, Instagram, horario con el día de hoy marcado)
  - Pie negro con el logo oscuro; botón flotante "Pedí tu turno" en el celular
States:
  - Si no cargan los precios: "Escribinos y te pasamos los valores." (no se inventa ninguno)
  - Movimiento reducido si el celular lo pide (accesibilidad)
"Pedí tu turno": va al Instagram hasta que esté el WhatsApp nuevo del sistema; cuando se carga en config/negocio.json, cambia solo.
