# Work Log

Chronological record of all meaningful work. Each entry covers one infrastructure task, user journey, or significant change.

## Format

### [Date] — [ID]: [Task/Journey Name]

- **Work Done**: [What was implemented]
- **Files Created/Modified**: [List]
- **Decisions**: [Any decisions made, or "none"]
- **Security Check**: [Pass/fail summary, or "not applicable"]
- **Tests**: [Tests created, or "none" / "not applicable"]
- **Notes**: [Anything relevant for future sessions]

## Log

### 2026-11-30 — Planificación (`/init-agent-system`)

- **Work Done**: plan completo a partir del workbook GUADADEV de Antonela y la arquitectura v2. Aprobado por Guada.
- **Files Created/Modified**: `START_PROJECT_PROMPT.md`, `planning/*`, `design/agent_system.md`, `architecture.md`, `data_model.md`, `design_summary.md`, `stack_selection.md`, `docs/nfr.md`, `docs/decision_log.md`, `implementation/*`, `skills/inventory.md`, `mcps/inventory.md`.
- **Decisions**: DEC-01 a DEC-08.
- **Security Check**: not applicable (sin código). El número personal de Antonela no se copió al proyecto.
- **Tests**: none.
- **Notes**: no se instalaron skills ni MCPs de terceros; cada integración se conecta cuando se construye.

### 2026-11-30 — Pre-flight: contratos de la API y pantallas
- **Work Done**: completé `design/api_contracts.md` (sin ningún DELETE; solo Antonela cambia turnos, señas y aprobaciones; ningún endpoint envía) y `design/ui_wireframes.md` (mobile-first: barra de abajo Inicio · Chat · Aprobar · Agenda · Clientas, con estados vacíos y de error). Actualicé `design/data_model.md` con la estructura real. Agregué `data/` al `.gitignore`.
- **Files Created/Modified**: `design/api_contracts.md`, `design/ui_wireframes.md`, `design/data_model.md`, `.gitignore`.
- **Decisions**: servicios y packs con campo `activo` (para "sacar" sin borrar).
- **Security Check**: not applicable (documentación).
- **Tests**: none.

### 2026-11-30 — IT-1: Adaptador de modelo
- **Work Done**: `LLM.complete()` con `mock` (por defecto, gratis) y `openai_compatible`. `modelo_de()` permite un modelo propio por agente desde la config. Los errores del proveedor no muestran detalles ni la key.
- **Files Created/Modified**: `backend/app/llm.py`, `backend/app/config.py`, `config/agents.json`.
- **Decisions**: copiado y adaptado del sistema de Maribel (mismo esquema).
- **Security Check**: pass. La key solo se lee de una variable de entorno; nada hardcodeado.
- **Tests**: 6 (mock, proveedor desconocido, falta de key, config en mock, modelo por agente).

### 2026-11-30 — IT-2: Base local con la estructura de Supabase
- **Work Done**: SQLite con las 9 tablas (`clientas`, `fichas`, `servicios`, `packs`, `pautas`, `horario`, `turnos`, `aprobaciones`, `actividad`) y el mismo esquema para Supabase. Arranca vacía. Bloqueo en código: solo `antonela` cambia el estado de un turno, marca la seña y carga precios (si no, `PermisoDenegado`). Los agentes solo crean turnos `pendiente`. Sin funciones para borrar, enviar ni cobrar. Clientas sin repetir por teléfono.
- **Files Created/Modified**: `backend/app/storage.py`, `backend/supabase/schema.sql`.
- **Decisions**: `telefono_clave` simple (SUPUESTO; lo afina Datos en UJ-2). Supabase sigue sin conectar (IT-4).
- **Security Check**: pass. Consultas parametrizadas; los nombres de columnas salen de listas fijas del código. RLS activado en `schema.sql`.
- **Tests**: 10.

### 2026-11-30 — IT-8: Cola de aprobaciones
- **Work Done**: `ColaAprobaciones`: un agente deja un borrador (esperando); solo Antonela aprueba (tal cual o corregido) o descarta; una decisión no se cambia; `texto_aprobado()` devuelve texto solo si está aprobado. No envía nada (el envío es de M2 y solo va a tomar lo aprobado).
- **Files Created/Modified**: `backend/app/approvals.py`.
- **Decisions**: en la API (IT-5) quién decide sale del login, nunca de lo que manda el pedido.
- **Security Check**: pass. La actividad anota el número de aprobación, nunca el texto ni la clienta.
- **Tests**: 8.

### 2026-11-30 — UJ-1 (parte de atrás): Orquestador + 4 skills + CLI
- **Work Done**: Orquestador que deriva por palabras clave de su skill (con IA solo si hay modelo y las palabras no alcanzan), frena antes lo que no hace ningún agente (tocar turnos o señas, plata, borrar), pregunta si no entiende y arma el reporte (mensajes esperando OK, consultas de hoy, turnos de mañana, quién no confirmó, señas que faltan, pedidos). Skills en vos: `derivar-pedidos`, `avisar-a-antonela`, `registrar-actividad`, `armar-reporte`. CLI: `pedir`, `reporte`, `actividad`.
- **Files Created/Modified**: `backend/app/orchestrator.py`, `backend/app/skills.py`, `backend/app/cli.py`, `skills/orquestador/*.md`, `backend/README.md`, `backend/tests/test_base.py`.
- **Decisions**: DEC-09 (filtro de lo que no hace ningún agente). Los agentes del config arrancan con `construido: false`; el Orquestador avisa que todavía no están armados.
- **Security Check**: pass. A Antonela nunca se le muestran detalles técnicos; la actividad no guarda el texto del pedido; el reporte nombra solo el nombre de quien no confirmó, nunca el teléfono.
- **Tests**: 14. Total: 38 pruebas, todas en verde (`python -m unittest discover -s tests`). Probado también a mano por el CLI.
- **Notes**: UJ-1 sigue `in_progress`: falta la pantalla de chat del panel (IT-7).

### 2026-11-30 — Folleto del local
- **Work Done**: Guada pasó dos imágenes del folleto (servicios, zonas, seguimiento). Transcripto a `Contexto/folleto-del-local.md`, imágenes en `Contexto/folleto/`. No tiene precios ni duraciones. Pregunta 13 nueva (cómo se cruzan los servicios del folleto con la lista de precios) y nota en la pregunta 5 (perímetros, plicometría y fotos en la ficha).
- **Files Created/Modified**: `Contexto/folleto-del-local.md`, `Contexto/folleto/*.jpeg`, `planning/questions.md`.
- **Security Check**: sin datos de clientas.

### 2026-11-30 — Marca y alcance nuevo
- **Work Done**: guardé los logos (`Contexto/marca/`) y la lámina de equipos (`Contexto/folleto/equipos.jpg`); completé `design/style_guide.md` con su marca (colores, tipografía, componentes mobile). Sumé equipos, gift card e Instagram a `Contexto/folleto-del-local.md`. Rearmé el plan a pedido de Guada: todos los agentes, crons y "opera solo" según las guías del curso (Días 13, 14, 15, 16, 18, 21). Recorté las preguntas a Antonela a 2 (chip y seña); el resto va con supuestos editables.
- **Files Created/Modified**: `Contexto/marca/*`, `Contexto/folleto/equipos.jpg`, `Contexto/folleto-del-local.md`, `design/style_guide.md`, `planning/questions.md`, `implementation/task_tracker.md`, `docs/decision_log.md` (DEC-10).
- **Decisions**: DEC-10 (propuesta). La imagen de la gift card no se guarda porque trae un número de teléfono.
- **Security Check**: sin datos de clientas ni números personales en el proyecto.
- **Tests**: none (planificación).

### 2026-11-30 — Vista previa del panel (pedido de Guada)
- **Work Done**: corrí la maquinaria (38 pruebas OK y 4 pedidos reales al Orquestador por el CLI). Armé una vista previa estática del panel con su logo y colores: Inicio, Chat (con las respuestas reales del Orquestador), Aprobar, Agenda y Clientas, en modo claro y oscuro, probada en tamaño celular. No está conectada a la base: es para mostrar cómo se va a ver. El panel de verdad es IT-7.
- **Files Created/Modified**: `frontend/vista-previa/index.html` (un solo archivo, logos adentro, se puede mandar por WhatsApp).
- **Decisions**: sin datos inventados: los números son los reales de la base vacía (todo en 0).
- **Security Check**: sin datos de clientas ni teléfonos.
- **Tests**: verificación visual en el navegador (375 px).

### 2026-11-30 — DEC-10 aprobada por Guada ("Sí, seguí")

### 2026-11-30 — IT-13: Cargar lo que ya sabemos del negocio
- **Work Done**: `config/negocio.json` con los datos reales (3 precios del workbook, packs 4 y 8 con 10%, horario L a V 10-19 y sáb 10-16, pautas de seña y cancelación) y supuestos marcados (60 min, volver a los 30 días, pautas de cambios y llegadas tarde). `cargar_negocio()` los carga en nombre de Antonela y nunca pisa lo que ella cambió. Nuevas funciones en la base (solo Antonela): `insertar_pack`, `guardar_pauta`, `guardar_horario`.
- **Files Created/Modified**: `config/negocio.json`, `backend/app/negocio.py`, `backend/app/storage.py`, `backend/app/cli.py` (`cargar-negocio`).
- **Decisions**: son datos reales, no de ejemplo; la base sigue arrancando vacía hasta que se corre `cargar-negocio`.
- **Security Check**: pass. Sin datos de clientas; permisos en código.
- **Tests**: 4.

### 2026-11-30 — IT-11: Agenda de tareas automáticas (crons)
- **Work Done**: `config/crons.json` con 8 tareas (reporte diario, recordatorios, no confirmados, seguimiento, reseñas, no vuelven, jefe de web, contenido), hora de Argentina (UTC-3 fija), días, destino y tope de gasto. TODAS APAGADAS. `AgendaAutomatica`: corre las prendidas una sola vez por horario, permite probarlas a mano, saltea las de agentes sin armar y anota cada corrida en `crons_corridas` (tabla nueva, también en `schema.sql`). Si una falla, se anota sin detalles y las demás siguen. CLI: `crons`, `correr-cron`, `crons-servir`.
- **Files Created/Modified**: `config/crons.json`, `backend/app/crons.py`, `backend/app/storage.py`, `backend/supabase/schema.sql`, `backend/app/cli.py`.
- **Decisions**: el tope de gasto se controla de verdad cuando haya proveedor real (IT-3). Prender cada tarea es IT-14, después de 3 pruebas reales.
- **Security Check**: pass. Ninguna tarea envía mensajes; errores sin datos.
- **Tests**: 6. Total: 48 en verde.

### 2026-11-30 — IT-5: API + login
- **Work Done**: API FastAPI (`backend/app/api.py`) con los contratos de `design/api_contracts.md`: login, chat, reporte, aprobaciones, turnos (estado y seña), clientas, negocio, pautas, claves, actividad y tareas automáticas. Quien actúa sale del token (siempre "antonela"). Sin DELETE. Errores en palabras simples, sin detalles. Cabeceras de seguridad (CSP, no-frame, nosniff, no-store). Límite de 5 intentos de login por minuto. `app/servidor.py`: `preparar` (crea `.env` con claves al azar y carga el negocio), `usuario` (Antonela escribe su contraseña; mínimo 10), y arranque en 127.0.0.1.
- **Files Created/Modified**: `backend/app/api.py`, `auth.py`, `servidor.py`, `storage.py` (usuarios, clientas), `orchestrator.py` (`datos_reporte`), `backend/requirements.txt`, `design/api_contracts.md`.
- **Decisions**: dependencias en `backend/.venv` (fuera de git). La base se usa de a un pedido por vez (candado).
- **Security Check**: pass. JWT_SECRET obligatorio de 32+; bcrypt; consultas parametrizadas; validación de largos y formatos.
- **Tests**: 11 de API.

### 2026-11-30 — IT-6: Claves cifradas
- **Work Done**: `credentials.py`: claves de nivel 3 cifradas con Fernet (ENCRYPTION_KEY del `.env`); solo nombres de una lista; el panel ve "cargada / falta", nunca el valor. Tabla `credenciales` (también en `schema.sql`). Incluye las de Telegram para IT-12.
- **Security Check**: pass. Probado que el valor no aparece ni en la respuesta ni guardado en claro.
- **Tests**: 2 (+1 en la API).

### 2026-11-30 — IT-7: Panel mobile-first con su marca (y UJ-1 completa)
- **Work Done**: `frontend/panel/` (index.html, estilos.css, app.js, logos): entrar, Inicio (reporte en tarjetas), Chat con el Orquestador, Aprobar (aprobar, corregir, descartar), Agenda (por día; confirmar, mover, cancelar, no vino, llegó la seña), Clientas (buscar y cargar), Más (servicios y precios, pautas editables, horario, tareas automáticas con "Probar", claves, actividad, salir). Modo claro y oscuro con su logo. Todo el texto con textContent.
- **Verificación**: levantado en 127.0.0.1:8000 y recorrido en tamaño celular (375 px) con un usuario de prueba: login, reporte, chat (derivó a Agenda y armó el reporte), Más con los datos del negocio. Sin errores en la consola.
- **Security Check**: pass. Sin HTML armado con datos; CSP sin scripts en línea.
- **Tests**: total 61 en verde con `.venv` (48 sin las dependencias, las de API se saltean).
- **Pendiente**: importar contactos (UJ-2), editar precios y horario desde el panel, Telegram (IT-12).

### 2026-11-30 — UJ-8: Página web (pedido de Guada: única, con movimiento, PRO)
- **Work Done**: web pública en `frontend/web/` servida en `/` (el panel pasó a `/panel`). Movimiento: luces de fondo, destellos, anillo de texto girando alrededor del logo, título palabra por palabra, frase escrita a mano, cinta de equipos, tarjetas con borde animado, camino que se dibuja al bajar, selector de zonas, gift card que gira, aparición al bajar y barra de progreso. Respeta "movimiento reducido". Dinámica: precios, packs, horario ("abierto ahora" en hora de Argentina), pautas y contacto salen de la base vía `GET /api/v1/publico`; si Antonela cambia algo en el panel, la web cambia sola. SEO local: título y descripción con Trelew, Open Graph y datos estructurados de Google (BeautySalon con dirección, horario y precios) generados en el servidor. Textos solo del folleto y del workbook; nada inventado.
- **Files Created/Modified**: `frontend/web/index.html`, `web.css`, `web.js`, imágenes (logos y equipos); `backend/app/api.py` (`/`, `/panel`, `/api/v1/publico`, ficha de Google); `config/negocio.json` (contacto; WhatsApp vacío); `design/api_contracts.md`, `design/ui_wireframes.md`.
- **Decisions**: "Pedí tu turno" va al Instagram hasta tener el número nuevo (cuando se carga, pasa solo a WhatsApp). Sin mapa embebido (solo enlace "Cómo llegar", sin rastreo).
- **Verificación**: recorrida en celular (375 px) y compu (1280 px): portada, cinta, tratamientos, camino, equipos (recortes correctos), precios en vivo, gift card, horario y cartel "Cerrado ahora · abrimos mañana a las 10:00". Sin errores en la consola.
- **Security Check**: pass. Lo público no incluye clientas ni teléfonos (probado). Texto de la base con textContent; datos estructurados escapados.
- **Tests**: 2 nuevos. Total 63 en verde con `.venv`.
- **Pendiente**: dominio, fotos reales, número de WhatsApp nuevo, agente de Actualización de la web y Jefe de web + SEO (UJ-9).

### 2026-12-01 — UJ-13, UJ-9 y web que se mantiene sola (pedido de Guada)
- **Work Done**:
  - **Cerrar y abrir horarios por chat** (skill `skills/orquestador/cerrar-horarios.md`, `app/cierres.py`, `app/disponibilidad.py`): entiende "el jueves no atiendo", "mañana cerrá de 15 a 19", "el sábado cierro a las 13", "el viernes abro a las 12", "a la tarde", "del 24/12 al 26/12", "volvé a abrir el jueves" y "¿qué días tengo cerrado?". Fechas y horas por código; si falta el día, pregunta. No toca turnos dados: avisa con nombres. Tabla `bloqueos` (no se borra: se desactiva). "Cancelá los turnos..." sigue siendo solo de Antonela y le sugiere cómo cerrar el día.
  - **Agente de Actualización de la web** (`app/agents/actualizacion_web.py`, skill `publicar-novedad`): "publicá en la web que..." → borrador tipo "web" a Aprobar → con el OK se publica en la sección Novedades. La IA no puede agregar números ni precios que Antonela no dijo. Desde el panel se puede "Sacar de la web".
  - **Jefe de web + SEO** (`app/agents/jefe_web.py`, skills `revisar-web` y `seo-local-trelew`): revisión con datos reales (dominio, Google Maps, WhatsApp, fotos, precios, pautas, novedades de más de 30 días, cierres, clics). Tarea automática `jefe_web_semanal` (apagada).
  - **Web**: "Próximos días" y "Abierto ahora" respetan los cierres; Novedades; Preguntas frecuentes armadas solo con datos de la base y escritas por el servidor; tratamientos escritos en la página (Google los lee); datos estructurados BeautySalon + FAQPage; `robots.txt` (sin /panel ni /api) y `sitemap.xml` + enlace canónico cuando haya dominio; panel con `noindex`. Contador de clics en "Pedí tu turno" (sin datos de la persona, con límite) que sale en el reporte diario y en la revisión semanal.
  - **Panel**: en Más, "Horarios cerrados" (Volver a abrir) y "Novedades en la web" (Sacar de la web); en Aprobar se marca "Para la web".
- **Decisions**: cerrar horarios es una orden directa de Antonela (queda a su nombre). "A la mañana" = hasta las 13 y "a la tarde" = desde las 13 (SUPUESTO).
- **Verificación**: por chat cerré el jueves 3/12 y la web lo mostró al instante como cerrado; después lo volví a abrir. Sin errores en la consola.
- **Security Check**: pass. Lo público no incluye clientas; clics sin IP guardada; textos con textContent; JSON-LD y preguntas escapados; nuevas acciones solo de Antonela.
- **Tests**: `tests/test_web_agentes.py` (27). Total 90 en verde con `.venv`.

### 2026-12-01 — UJ-14: Promociones del día (pedido de Guada) y preparación para publicar (IT-10)
- **Work Done**:
  - **Promos por chat**: "la promo de hoy es...", "promo hasta el sábado: ...", "promo de esta semana: ..." → el agente de Actualización de la web (skill `skills/actualizacion_web/publicar-promo.md`) arma la publicación con el texto exacto de Antonela, calcula hasta cuándo vale (por defecto solo hoy) y la deja en Aprobar. Con el OK aparece en la sección **Promociones**, arriba de todo en la web: tarjeta animada, "Solo por hoy" / "Hasta el ...", cuenta regresiva hasta el cierre y botón "La quiero" (WhatsApp con el texto de la promo cuando esté el número; hoy, Instagram). Vencida, se saca sola. Lista "Prioridad" en `derivar-pedidos`: promo/oferta va siempre a Actualización de la web.
  - Tabla `borradores_web` (qué es y hasta cuándo) y columnas `clase`/`vence` en `novedades` (con migración para la base existente). Panel: "Novedades y promos en la web" con "Sacar de la web".
  - Clics en "La quiero" se cuentan igual que "Pedí tu turno".
  - **Publicar**: `Dockerfile` (sin root, base en volumen `/app/data`, chequeo de salud), `.dockerignore` (sin `.env`, datos, docs ni pruebas), `docker-compose.yml`, guía `deployment/docs/deployment_guide.md` (EasyPanel paso a paso). El servidor carga solo los datos del negocio al arrancar y toma la IP real detrás del proxy.
- **Verificación**: promo de prueba creada por el CLI y aprobada en la base local → se ve en la web con cuenta regresiva; sin errores en la consola. (Vence sola hoy; la base local se reinicia antes de publicar.) `docker build` no se pudo probar: Docker Desktop apagado.
- **Security Check**: pass. Promos con aprobación; la IA no agrega números; nada de clientas en lo público; imagen sin secretos.
- **Tests**: 7 nuevos. Total 97 en verde con `.venv`.

## 2026-12-01 — Repositorio en GitHub y link de prueba en Render (IT-10)
- git iniciado y subido al repo privado de Guada (rama main). Fuera del repo: `.env`, `data/`, `Contexto/folleto/` (pueden tener números personales), `*.zip`.
- `render.yaml` (Blueprint, Docker, plan Free) para un link de prueba. Cambios: el servidor usa `PORT` si existe; `SITIO_PRUEBA=1` pone `noindex` y robots `Disallow: /`; ENCRYPTION_KEY que no es Fernet (la que genera Render) se deriva con SHA-256 si tiene 32+ caracteres; `PANEL_USUARIO`/`PANEL_CONTRASENA` crean el usuario al arrancar solo si no existe (Render gratis no tiene consola).
- Seguridad: las variables del panel las carga Guada en Render (sync: false), nunca en el repo. 100 pruebas pasan.

## 2026-12-01 — Publicado en Render (IT-10, link de prueba)
- Guada creó la cuenta en Render con GitHub. Render estaba instalado solo en la organización No-Country: se instaló la app de Render en la cuenta personal, solo para este repositorio. Blueprint sin pedir tarjeta.
- Primer servicio (`antonela-bienestar-y-belleza`, Blueprint "antonela"): **Failed**. Causa: `PANEL_CONTRASENA` con menos de 10 caracteres → `hashear` tiraba AuthError y el servidor salía con estado 1.
- Segundo Blueprint ("AntonelaG") → servicio `antonela-bienestar-y-belleza-aqwe`, **Live**: https://antonela-bienestar-y-belleza-aqwe.onrender.com (web) y `/panel`.
- **Arreglo en el código** (`backend/app/servidor.py`): una contraseña corta en las variables ya no tira abajo la web; no crea el usuario y deja un aviso en el registro. Prueba nueva en `tests/test_api.py`. 101 pruebas en verde. Pendiente de subir a GitHub (con OK de Guada).
- **Verificación** (navegador integrado): web en celular (375 px) y escritorio: carga, precios y horario en vivo desde `/api/v1/publico`, sin desborde horizontal, sin errores en la consola. `X-Robots-Tag: noindex, nofollow` y robots `Disallow: /`. `/panel` muestra el login en celular y escritorio, sin errores. Login real: lo prueba Guada (el primer intento falló porque usó el nombre del Blueprint como usuario).
- **Login confirmado** por Guada después del deploy del commit 307fc3a (arreglo subido).
- **Pendiente**: borrar el servicio y Blueprint viejos que fallaban; recordar que en el plan gratis la base se borra al reiniciar y la primera visita tarda ~1 minuto.

## 2026-12-01 — UJ-7: Equipo de contenido para Instagram (Día 13)
- **Plan**: aprobado por Guada en el chat ("Sí, arrancá") después de leer la guía del Día 13 (`CURSO/MODULO 13/material-dia13`). El sistema de Maribel no tiene equipo de contenido: no había nada para copiar.
- **Work Done**:
  - Agente `contenido` (`backend/app/agents/contenido.py`) con los 4 roles del curso adaptados: **Radar** elige el tema del banco (formato del día, temporada, molde distinto al anterior, no repite las últimas 5, pedidos puntuales como "un reel sobre drenaje"); **Guionista** usa la pieza del banco sin IA o pide una versión nueva por el adaptador (JSON); **Editora** revisa con código (números que no están en la base, $ y %, palabras prohibidas, señales de IA, largos, portada de 7 palabras, viñetas/emojis) y devuelve hasta 2 veces; si no pasa, se usa la pieza del banco y se avisa; **Diseñadora** arma la guía para Canva o para grabar con la marca. Tope: 6 esperando.
  - Skills en `skills/contenido/`: estrategia (pilares × ángulos, voz, cierre, prohibidas), radar, guionista, editora, disenadora, contenido-del-dia, criterio y **banco de 12 piezas** escritas solo con el folleto (7 carruseles, 5 reels; la gift card solo en noviembre y diciembre).
  - Cola: tipo nuevo `instagram` (migración que copia la tabla para bases viejas, sin perder nada). Tabla `piezas_contenido` (también en `schema.sql`, con RLS). Aprobar NO publica.
  - Panel: chip "Contenido de hoy" en el Chat; en Aprobar, "Para Instagram", "Copiar texto del posteo", y al aprobar se copia solo; sección "Listas para publicar en Instagram" (`GET /api/v1/instagram/aprobadas`). Marca de versión `?v=` en app.js y estilos para que el celular no use la versión vieja guardada.
  - Cron `contenido_semanal` → `contenido_diario` (lunes a sábado 8:00, APAGADO).
- **Verificación**: servidor de prueba con base temporal, panel en 375 px: "Contenido de hoy" → reel del drenaje en Aprobar; Aprobar → pasa a "Listas para publicar"; "Copiar texto" → "Copiado". Sin errores en la consola. Simulación de 2 semanas: no repite temas, respeta el formato del día y la gift card sale en diciembre (no en marzo).
- **Security Check**: pass. Sin secretos; nada se publica ni se envía; la IA no puede meter precios, números ni promesas (la Editora lo frena); texto con textContent; endpoint nuevo con login; sin datos de clientas.
- **Tests**: `tests/test_contenido.py` (19) + 1 en `test_api.py`. Total 121 en verde con `.venv`.
- **Pendiente**: llave de IA para que escriba piezas nuevas; casos, opiniones y textos de Antonela; referentes (para que el Radar mire afuera); fotos del local y los equipos; 3 pruebas reales con Antonela; prender el cron después.

## 2026-12-01 — UJ-15: "Mi estética", los agentes trabajando en el panel
- **Plan**: Guada pidió estética virtual, biblioteca, imágenes con su marca (3 por día), videos y publicación diaria. Plan aprobado ("Sí, arrancá") con el orden de DEC-11 y publicando solo lo aprobado. Este paso: la estética virtual.
- **Work Done**: `config/estetica.json` (5 salas, ficha de cada agente: puesto, qué hace, lo que nunca hace; el equipo de contenido con sus 4 integrantes). `backend/app/estetica.py` arma el estado con datos reales: no armado → "Todavía no llega"; actividad en los últimos 10 minutos → "Trabajando ahora"; actividad o tarea automática hoy → "Hizo N cosas hoy"; si no, "Esperando un pedido". Cuenta lo que dejó en Aprobar y traduce la actividad para Antonela ("Recibió tu pedido y se lo pasó a Equipo de contenido"). `GET /api/v1/estetica` (con login, solo lee). Panel: pestaña "Estética" (barra de 6 botones), salas de vidrio con su rosa, avatares con latido cuando trabajan y el equipo de contenido "tecleando", ficha que sube desde abajo con lo de hoy y botón a Aprobar o al Chat; se actualiza cada 30 s; respeta "reducir movimiento". Versión `?v=est1`.
- **Verificación**: servidor de prueba con base temporal, 375 px: pedí el contenido del día → Orquestador y Equipo de contenido "Trabajando ahora", "1 para vos"; la ficha muestra "17:47 Te dejó algo para aprobar" y el botón lleva a Aprobar. Sin errores nuevos en la consola.
- **Security Check**: pass. Endpoint con login y solo lectura; la actividad no tiene datos de clientas (prueba incluida); todo con textContent.
- **Tests**: `tests/test_estetica.py` (6). Total 127 en verde con `.venv`.

## 2026-12-01 — Fotos y video reales del local (pedido de Guada)
- **Plan**: aprobado por Guada ("Sí, sumalas"). Después pasó un video corto del local para usar de fondo.
- **Work Done**:
  - 4 fotos de Antonela en `frontend/web/fotos/` (gabinete de masajes, gabinete con equipos, herramientas de madera, gift card): achicadas (máx. 1400 px, menos de 150 KB) y **sin datos ocultos** (EXIF/ubicación). La gift card se **recortó por arriba de la línea de contacto** porque mostraba el número de WhatsApp personal; el original no se guarda.
  - Web: sección nueva **"Conocé el local"** (galería que se desliza en el celular y grilla de 3 en la compu), foto de la gift card en "Gift card" y fotos en los datos para Google (JSON-LD).
  - **Video de fondo** en la portada (`frontend/web/video/recorrido-del-local.mp4`, 7,5 s, 1,5 MB, recorrido por paredes, diplomas y flores, **sin personas y sin sonido**): silenciado, en bucle, con velo rosa para que se lea el texto; se oculta si el celular tiene "reducir movimiento".
  - Contenido: cada pieza del banco dice qué foto usar (`foto:`) y la guía de la Diseñadora indica dónde encontrarla. Las herramientas de madera **no se usan en contenido** hasta que Antonela confirme si hace maderoterapia (no está en el folleto).
  - El Jefe de web deja de marcar "faltan fotos reales".
- **Verificación**: servidor de prueba, 375 px: video visible detrás del logo con el texto legible, galería y gift card cargan, sin desborde horizontal ni errores en la consola.
- **Security Check**: pass. Sin número personal; sin EXIF; video revisado cuadro por cuadro (sin clientas) y sin pista de audio.
- **Tests**: `tests/test_fotos.py` (7). Total 134 en verde con `.venv`.
- **Pregunta para Antonela**: ¿hace maderoterapia? Si sí, se suma como servicio y como tema de contenido.
- **Maderoterapia (confirmado por Guada, 01/12)**: Antonela hace maderoterapia. Se sumó una tarjeta "Maderoterapia" en Tratamientos de la web (solo: técnica manual con herramientas de madera, según la evaluación), la foto de la galería dice "Nuestras herramientas de maderoterapia", la descripción para Google la incluye, y una pieza nueva en el banco de contenido (carrusel "Maderoterapia: qué es", con la foto de las herramientas). Anotado en `Contexto/folleto-del-local.md` como dato fuera del folleto. **Precio, duración y zonas: PENDIENTE** (los carga Antonela; no se agregó a la lista de precios). 135 pruebas en verde.

## 2026-12-01 — "Equipo en vivo" arriba de Mi estética (pedido de Guada)
- **Plan**: Guada pegó un pedido de "Centro de mando en tiempo real". Eligió sumarlo a "Mi estética" del panel de Antonela, con sus datos reales y su marca (no una app aparte en React, ni fondo oscuro, ni fotos de personas de Unsplash).
- **Work Done**:
  - `backend/app/estetica.py`: `GET /api/v1/estetica` ahora trae `ahora`, `feed` (lo de hoy de los agentes, lo más nuevo arriba, con `pasa_a` cuando el Orquestador le pasa un pedido a otro), y por agente `esperando` (hasta 3, con resumen corto y, si es de Instagram, el texto del posteo para copiar) y `ultima`; `resumen.esperan_ok`.
  - Panel: cabecera fija "Equipo en vivo" (cuántos trabajan, cuántos esperan tu OK, botón Pausar/Reanudar la vista), carrusel de caras con anillo y estado (En vivo / Tu OK / N hoy / Libre / Pronto; tocás uno y filtra), tarjetas ámbar con **Aprobar** (aprueba de verdad y copia el posteo) y **Corregir** (lleva a Aprobar), feed con punto verde que late, barra fina, "escribiendo…" y traspasos "Orquestador ➔ Equipo de contenido", relojes que corren cada segundo (hora del servidor) y recarga cada 15 s. Las salas siguen abajo.
  - **Simulador** ("Simular flujo en vivo"): cada 3 s muestra traspasos, progreso y pedidos de aprobación con los agentes reales; cartel "Simulación: nada de esto es real ni se guarda"; sus botones no aprueban nada.
  - Datos de Antonela: casi todos los tratamientos duran una hora (confirmado por Guada): `config/negocio.json` y la maderoterapia en `Contexto/folleto-del-local.md`.
- **Verificación**: 375 px con servidor de prueba: cabecera, caras, tarjeta ámbar, feed y traspasos; simulación (y que sus botones no aprueban); Aprobar real desde la tarjeta deja la cola en 0. Sin errores en la consola.
- **Security Check**: pass. Solo Antonela (login); aprobar usa la misma API y reglas de siempre; la simulación no llama a la API; textos con textContent; sin datos de clientas en el feed.
- **Tests**: 2 nuevos en `tests/test_estetica.py`. Total 137 en verde.

## 2026-12-01 — Más fotos y videos del local (pedido de Guada: "sutil, que no quede cargado")
- **Fotos**: de 5 fotos de la recepción y la sala de espera se sumaron 2 a "Conocé el local" (sala de espera y recepción con el corazón). Se taparon con desenfoque el **número de WhatsApp pegado en la puerta** y el **código QR de WhatsApp** del mostrador; sin EXIF; menos de 180 KB. Las otras 3 eran casi iguales: no se suman para no cargar la web.
- **Videos** (5 archivos = 3 distintos): ninguno va a la web. Recepción y puerta tienen **sonido** (no se pudo escuchar ni sacar sin ffmpeg); el de la llegada muestra **una persona** en la recepción. Quedan para el equipo de contenido (Antonela los tiene en el celu), con cuidados anotados en `skills/contenido/disenadora.md` (cortar antes de la persona; que no se lea el WhatsApp de la puerta).
- Contenido: "Cuidarte no es un capricho" usa la sala de espera y "Desconfiá de los cambios exprés", la recepción.
- **Pendiente**: la foto de la máquina de depilación láser (Alma Soprano Ice Platinum) llegó solo como imagen en el chat, sin archivo; además el servicio no figura en el folleto y en la puerta dice "depilación definitiva" (palabra que el contenido no usa). Se espera el archivo y la confirmación de Guada/Antonela.
- 137 pruebas en verde.
- **Depilación láser (confirmado por Guada, 01/12)**: foto del equipo recortada sin el texto de la historia ("10 42", "SEGUIMOSSS...") y sumada a "Conocé el local"; tarjeta "Depilación láser" en Tratamientos (equipo Soprano Ice Platinum de Alma; plan y sesiones en la evaluación); descripción para Google; pieza nueva en el banco ("Depilación láser: cómo la trabajamos", con su foto). Nunca "definitiva" (prueba incluida). Anotado en `Contexto/folleto-del-local.md`. Precio y zonas: PENDIENTE. 138 pruebas en verde.

## 2026-12-01 — Pie legal y accesos rápidos en la web (pedido de Guada, versión ajustada a lo real)
- **Plan**: Guada pegó un pedido de "app para clientas con equipo en vivo" (fotos de especialistas inventadas, equipo atendiendo en tiempo real, 24 hs de aviso, matrícula, otros colores). Se le explicó por qué no (engañaría a las clientas; no hay agentes de turnos todavía; datos inventados) y aprobó la versión real: pie legal + nota + accesos rápidos.
- **Work Done**: accesos rápidos al final (Pedí tu turno / Ver tratamientos / Escribinos; WhatsApp cuando esté el número, si no Instagram). Pie legal con 3 ventanitas (`<dialog>`, no sacan de la página): **Privacidad y datos** (qué se guarda, datos de salud y piel confidenciales, todo lo revisa Antonela, sin cookies de seguimiento, Google Fonts, cómo pedir ver/corregir/borrar, texto de la Ley 25.326 y la AAIP), **Turnos y cancelaciones** (sale de las pautas reales de la base) y **Botón de arrepentimiento** (10 días corridos para pagos a distancia; botón que abre el chat). Nota: "Atención asistida por nuestro equipo virtual. Todo tratamiento requiere evaluación profesional presencial." Campos nuevos en `config/negocio.json` → contacto: `habilitacion` y `email_datos` (vacíos; si se cargan, aparecen solos).
- **Verificación**: 375 px: accesos, pie y ventanitas (abren, muestran las 4 pautas reales y cierran), sin desborde ni errores.
- **Security Check**: pass. Sin teléfono personal; textos con textContent; nada nuevo en la API salvo dos campos públicos vacíos.
- **Tests**: `tests/test_legal.py` (4). Total 142 en verde.
- **Para Guada**: los textos legales son una base; conviene que los mire un contador o abogado. Faltan de Antonela: habilitación municipal y un mail para pedidos de datos.
- **Fotos de equipos (pedido de Guada, 01/12)**: las herramientas de maderoterapia y la máquina de depilación láser pasaron de "Conocé el local" a "Nuestros equipos" (mismo círculo que la lámina, con la foto real). "Conocé el local" queda con 4 fotos del lugar. 143 pruebas en verde.

## 2026-12-01 — UJ-20 Gift card con Mercado Pago (modo prueba) — plan aprobado por Guada
- **Leído**: `docs/project_memory.md`, `implementation/task_tracker.md`, `CLAUDE.md`, `backend/app/api.py`, `storage.py`, `credentials.py`, la web y el panel.
- **Backend**: `backend/app/giftcards.py` (nuevo): ajustes (valores = monto o servicio de la lista, vigencia en meses, modo prueba/real), preferencia de **Checkout Pro**, verificación de cada pago **preguntándole a la API de MP** (aprobado + mismo monto + ARS + referencia `GC-<id>` + misma cuenta y modo), firma opcional del aviso (`x-signature`). Tablas `gift_cards` (pendiente, pagada, canjeada, vencida; código `BYB-XXXX-XXXX`; link secreto para verla) y `ajustes`, en SQLite y en `backend/supabase/schema.sql`. Claves nuevas: `MP_ACCESS_TOKEN_PRUEBA`, `MP_ACCESS_TOKEN`, `MP_WEBHOOK_SECRET`. Endpoints en `design/api_contracts.md`. La dirección pública sale de `SITIO_URL`, de `RENDER_EXTERNAL_URL` (Render la pone sola) o del dominio.
- **Web**: botón "Regalá una gift card" → formulario (quién regala, para quién, qué regala, mensaje, mail o WhatsApp) con validación → Mercado Pago → al volver, la gift card con la marca y el código, y "Descargar la gift card" (PNG hecho en el navegador). Si el pago no se aprobó, lo dice; si está en proceso, se actualiza sola. Sin claves o sin valores: "Escribinos para comprarla".
- **Panel** (Más): "Gift cards" (si se puede comprar, modo, qué falta, aviso de la base fija), valores (monto o servicio), vigencia, interruptor "Cobrar de verdad", lista con filtros (Para usar, Canjeadas, Sin pagar, Vencidas, Todas) y "Marcar como canjeada". Las claves de MP aparecen con nombre claro en Claves.
- **Verificación**: 375 px con un MP simulado: formulario y sus errores, vuelta de MP con la gift card pagada, imagen descargable, panel (estado, valores, lista y canje). Sin errores en la consola.
- **Security Check**: pass. Sin datos de tarjeta (se paga en MP). Claves cifradas y nunca devueltas. Monto del lado del servidor. Pago verificado contra la API de MP; un aviso repetido o de otra cuenta no cambia nada; firma opcional. La gift card solo se ve con el link secreto (24 bytes al azar) y el código solo aparece si está pagada. Límites: 5 compras cada 10 min por IP y 120 avisos por minuto. Textos con textContent. Ningún dato de la compradora va a MP. Canje solo con el login de Antonela.
- **Tests**: `tests/test_giftcards.py` (13): sin claves, pago aprobado, vuelta de MP sin aviso, rechazado, avisos falsos (inventado, basura, otra cuenta, monto menor, otra moneda), aviso repetido, firma, canje, vencida, validaciones, límite, modo real con y sin base fija, claves que no se filtran. La prueba que vigila "no hay funciones para cobrar" ahora deja pasar solo las 3 que **anotan** un pago ya confirmado por MP, y además prohíbe "devolver", "reembolso", "refund" y "transferir". **156 pruebas en verde.**
- **Riesgos que quedan**: en Render gratis la base se borra (por eso el modo real pide `BASE_FIJA=1`). Si el aviso de MP llega con el servicio dormido, la gift card se confirma igual cuando la clienta vuelve a la web (se le pregunta a MP en ese momento). Falta la prueba con claves y tarjetas de prueba reales de MP en el link de Render.

## 2026-12-01 — UJ-21 Antonela le habla al Orquestador (micrófono con ElevenLabs) — plan aprobado por Guada
- **Leído**: `docs/project_memory.md`, `implementation/task_tracker.md`, `CLAUDE.md`, `backend/app/llm.py`, `credentials.py`, `api.py`, `giftcards.py` (para seguir el mismo patrón de cliente simulado), el chat del panel. Documentación oficial de ElevenLabs (01/12/2026): Speech to Text convert, capacidades, modelos, precios.
- **Backend**: `backend/app/voz.py` (nuevo): adaptador `Voz` + proveedor `ElevenLabs` (multipart a `/v1/speech-to-text`, `xi-api-key`, `scribe_v3`, `language_code=es`, `tag_audio_events=false`). `config/voz.json` (proveedor, modelo, idioma, límites). Clave nueva `VOZ_API_KEY` en `credentials.py`. Endpoints `GET /api/v1/voz` y `POST /api/v1/voz/texto` en `api.py` (el audio se lee en memoria con tope de 2 MB y se descarta; la llamada a ElevenLabs corre fuera del candado de la base).
- **Panel**: botón de micrófono en el chat (tocar = grabar, tocar = terminar, corte a los 60 s, latido rojo mientras graba). El texto aparece en la cajita y Antonela lo manda con ➤. Mensajes debajo de la cajita: "Te escucho… N s", "Pasando tu audio a texto…", "Revisalo y tocá ➤", "Falta conectar la voz…" (sin llave) y "No tengo permiso para usar el micrófono…". Chrome/Android manda webm, iPhone manda mp4. En Claves aparece "Voz · llave de ElevenLabs (micrófono del chat)".
- **Verificación**: 375 px con servidor local, base temporal y ElevenLabs simulado: el botón entra al lado de ➤, sin llave avisa, con llave + micrófono bloqueado avisa cómo permitirlo, y el envío de audio desde la página devuelve el texto. Sin errores en la consola. **No se pudo grabar audio real** (el navegador de prueba bloquea el micrófono): falta probarlo en el celular con la llave real.
- **Security Check**: pass. Llave nivel 3 cifrada, nunca en el navegador ni en el código ni devuelta. Solo con login. Tipo de audio en lista blanca, mínimo 1 KB, máximo 2 MB (también si el navegador miente el largo), tope por hora para no gastar la cuenta. Errores del proveedor sin detalles. El audio no se guarda en la base ni en archivos ni en registros. Texto con textContent.
- **Tests**: `tests/test_voz.py` (16): sin login, sin llave, con llave, texto al chat, iPhone (mp4), muy largo, muy corto, tipo raro, proveedor caído, nada entendido, tope por hora, proveedor desconocido en la config, audio no guardado, llave no devuelta, pedido a ElevenLabs armado según la documentación y errores sin detalles. **172 pruebas en verde** (incluye las de la gift card de la otra sesión).
- **Riesgos que quedan**: ElevenLabs guarda registros del audio (retención cero solo para empresas): solo para Antonela, nunca audios de clientas. El plan gratis no permite uso comercial (Starter US$ 6/mes sí). El límite de duración real lo pone el celular (60 s); el servidor lo controla por tamaño.

## 2026-12-02 — UJ-17 Contenido: 3 publicaciones por día y carrusel en imágenes — plan aprobado por Guada (01/12)
- **Leído**: `docs/project_memory.md`, `implementation/task_tracker.md`, `CLAUDE.md`, `backend/app/agents/contenido.py`, `skills/contenido/*`, `storage.py`, `api.py`, el Aprobar del panel y `CURSO/MODULO 13/material-dia13/agentes-nuevos/contenido/guia-carruseles.md`.
- **Equipo de contenido**: "Contenido de hoy" arma el **paquete del día** (`skills/contenido/radar.md` → "Paquete del día"): (a) **carrusel**, (b) **reel de texto animado** (texto de cada pantalla + guía; el video se arma en UJ-18, con ffmpeg en el VPS) y (c) **video de Antonela hablando** (guion + la foto del equipo o del gabinete). Cada una va por separado a Aprobar (tipo `instagram`). El Radar elige 3 temas distintos y sin repetir los últimos (`sin_repetir: 6`); tope de 9 esperando. Si descarta una, el paquete completa la que falta. Pedidos puntuales ("un reel de texto", "un video sobre drenaje", "otra idea") hacen una sola. La Editora sigue igual (sin precios, números inventados, promesas ni palabras prohibidas). Cron `contenido_diario` sigue **apagado**.
- **Base**: `piezas_contenido` acepta `reel_texto` y `video_hablado` y tiene `datos` (placas y foto, sin datos de clientas). Migración que copia la tabla sin perder nada (como la del tipo `instagram`); también en `backend/supabase/schema.sql`.
- **Placas** (`backend/app/placas.py` + `config/marca.json`): PNG 1080 x 1350. Fondo como la portada de la web (pedido de Guada del 02/12): degradé radial rosa + "aurora" (#F6C9D6, #FBE0C9, #EBC6E0, borrosa y con multiply) + tarjeta de vidrio detrás del texto; títulos Cormorant Garamond en bordó #6E2A3A con una palabra en rosa #E07A9B, texto Montserrat, frase "a mano" en Great Vibes, logo, flechita de "deslizá" y foto real en la portada. La de cierre en bordó con la firma "Cuidar tu cuerpo también es bienestar". Mide el texto, achica hasta el mínimo y **avisa** si no entra (nunca corta); margen 10%; control de calidad (cantidad de placas, palabras, portada ≤7, cierre, palabra destacada). Las 9 piezas del banco entran sin avisos.
- **Fuentes** (dentro del repo, licencia SIL OFL 1.1, con su OFL.txt): Cormorant Garamond, Montserrat y Great Vibes, bajadas del repositorio oficial de Google Fonts en GitHub (`github.com/google/fonts`, carpeta `ofl/`). Pillow agregado a `backend/requirements.txt`.
- **API**: `GET /api/v1/contenido/{id}` y `GET /api/v1/contenido/{id}/placas/{n}` (PNG), solo con login; CSP con `img-src blob:` para mostrarlas. "Listas para publicar" muestra hasta 9.
- **Panel**: en Aprobar y en "Listas para publicar", tira deslizable con las placas, "Descargar N", "Descargar las N placas" y "Compartir (Instagram)" si el celu lo permite. El video hablado y el reel muestran su foto con "Descargar la foto".
- **Verificación**: 375 px con servidor local y base temporal: 3 tarjetas, 5 placas de 1080x1350 cargadas, fotos, aprobadas con sus placas, sin desborde ni errores.
- **Security Check**: pass. Placas solo con login, `Cache-Control: private, no-store`; nombre de foto validado (sin rutas); sin datos de clientas en las piezas; textos con textContent; fuentes y Pillow de fuentes oficiales.
- **Tests**: `tests/test_placas.py` (10) + `test_contenido.py` actualizado (paquete, temas distintos, completar el paquete, tope, pedido puntual, base vieja). **185 pruebas en verde** (incluye gift card y voz).
- **Riesgos / pendiente**: si Antonela corrige el texto en Aprobar, las placas no cambian (salen del texto original). En Render gratis no se guarda nada entre deploys. El reel de texto como video y los subtítulos: UJ-18 (VPS).
