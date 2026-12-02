# API Contracts

> Se construye en IT-5 (API + login) e IT-7 (panel). En M0 todo se prueba por la línea de comandos (`backend/app/cli.py`), que llama a las mismas funciones que va a usar la API.

## Base URL

`/api/v1`

## Authentication

- Todo pide `Authorization: Bearer <token>` menos `POST /auth/login` y el webhook de WhatsApp (M2, que se valida con la firma de Meta).
- Un solo rol: `admin` (Antonela). PENDIENTE pregunta 6: si la otra persona usa el sistema y qué ve.
- Token JWT con vencimiento (`JWT_EXPIRATION`). Contraseña con bcrypt.

## Reglas para todos los endpoints

- **No hay ningún DELETE.** Nada se borra (regla de Antonela).
- **Solo Antonela** cambia el estado de un turno, marca la seña y decide una aprobación. Los agentes no tienen endpoints para eso: llaman funciones internas que ya lo bloquean en código.
- **Ningún endpoint envía mensajes.** Lo aprobado queda listo; el envío por WhatsApp es de M2 y solo toma lo aprobado.
- Los errores no muestran detalles técnicos ni datos de clientas.

## Endpoint Format

```
[METHOD] /path
Auth: required | public
Request: { field: type }
Response 200: { field: type }
Response 4xx: { error: string, message: string }
```

## Endpoints

### Auth
```
POST /auth/login
Auth: public
Request: { usuario: string, contrasena: string }
Response 200: { token: string, vence: datetime }
Response 401: { error: "credenciales", message: "Usuario o contraseña incorrectos" }
```
Límite de intentos por IP (5 por minuto).

### Chat con el Orquestador (UJ-1)
```
POST /chat
Auth: required
Request: { texto: string (1-1000) }
Response 200: { agente: string | null, respuesta: string }
```
`agente` = a quién se lo pasó (`reporte`, `datos`, `agenda`...; `null` si no entendió).

```
GET /reporte
Auth: required
Response 200: { texto: string, esperando_ok: int, turnos_manana: int, sin_confirmar: [string], senas_pendientes: int }
```

### Aprobaciones (IT-8)
```
GET /aprobaciones?estado=esperando
Auth: required
Response 200: [{ id, agente, clienta: {id, nombre}, borrador, estado, creado }]

POST /aprobaciones/{id}/aprobar
Auth: required (admin)
Request: { texto_final?: string }   // si Antonela lo corrigió
Response 200: { id, estado: "aprobado" }
Response 409: { error: "ya_decidida", message: "Esa ya la decidiste antes" }

POST /aprobaciones/{id}/descartar
Auth: required (admin)
Response 200: { id, estado: "descartado" }
Response 409: { error: "ya_decidida", ... }

GET /instagram/aprobadas          // UJ-7: lo último aprobado para Instagram (no publica nada)
Auth: required
Response 200: [{ id, texto, decidido }]   // máximo 5, la más nueva primero
```
`tipo` de una aprobación: `mensaje` (para una clienta), `web` (novedad o promo: al aprobarla se publica en la web) o `instagram` (contenido del día: aprobarla no publica nada; el panel copia el texto del posteo).

### Clientas y fichas (UJ-2)
```
GET /clientas?buscar=texto
Auth: required
Response 200: [{ id, nombre, telefono, origen, fecha_alta, ultima_visita }]

POST /clientas
Auth: required
Request: { nombre: string, telefono: string, origen: string }
Response 200: { id }
Response 409: { error: "repetida", message: "Ya tenés una clienta con ese teléfono" }

PATCH /clientas/{id}
Auth: required
Request: { nombre?, telefono?, origen? }

POST /clientas/importar
Auth: required
Request: archivo de contactos exportado del celular (.vcf o .csv, máx. 2 MB)
Response 200: { entraron: int, repetidas: int, sin_telefono: int }

GET /clientas/{id}/ficha
PUT /clientas/{id}/ficha
Request: { tratamientos: string, notas: string }   // PENDIENTE pregunta 5; nada de salud por ahora
```

### Turnos (UJ-4, UJ-5)
```
GET /turnos?dia=YYYY-MM-DD
Auth: required
Response 200: [{ id, clienta, servicio, inicio, estado, sena, confirmo_clienta }]

GET /turnos/libres?servicio_id=&dia=YYYY-MM-DD
Auth: required
Response 200: [ "HH:MM" ]     // lo calcula el código con horario + duración (PENDIENTE pregunta 2)

POST /turnos/{id}/estado
Auth: required (admin)
Request: { estado: "confirmado" | "movido" | "cancelado" | "ausente", nuevo_inicio?: datetime }
Response 403 si no es Antonela.

POST /turnos/{id}/sena
Auth: required (admin)
Request: { sena: "recibida" }
```
Los turnos nuevos los crea la Agenda (siempre `pendiente`, seña `pendiente`). No hay endpoint para que otro los cree confirmados.

### Servicios, packs, pautas y horario
```
GET  /negocio            -> { servicios, packs, pautas, horario }   (hecho)
PUT  /pautas/{tema}      Request: { texto }   tema: sena | cancelacion | cambios | llegadas_tarde | otra   (hecho)
PUT  /servicios/{id}, POST /servicios, PUT /packs/{id}, PUT /horario   (pendiente)
Auth: required (admin)
```
Los precios y las pautas los carga Antonela; el sistema no los inventa. Para "sacar" un servicio se marca inactivo, no se borra.

### Credenciales (IT-6, nivel 3)
```
GET /credenciales
Response 200: [{ nombre, cargada: bool, actualizada }]   // nunca devuelve el valor
PUT /credenciales/{nombre}
Request: { valor: string }    // se guarda cifrado con ENCRYPTION_KEY
```
Nombres: `LLM_API_KEY`, `SUPABASE_URL`, `SUPABASE_KEY`, `WHATSAPP_TOKEN`, `WHATSAPP_PHONE_ID`, `WHATSAPP_VERIFY_TOKEN`.

### Mi estética (los agentes trabajando)
```
GET /estetica
Auth: required
Response 200: { salas: [{ id, nombre, frase, agentes: [{ id, nombre, puesto, equipo[], hace, nunca,
                estado: "trabajando"|"trabajo_hoy"|"tranquilo"|"no_llega", cosas_hoy, para_aprobar,
                hoy: [{ hora, texto }], tareas_automaticas_hoy }] }],
                resumen: { armados, total, trabajando, cosas_hoy } }   // solo lee; sin datos de clientas
```
Salas y textos en `config/estetica.json`. "trabajando" = hizo algo en los últimos 10 minutos.

### Actividad
```
GET /actividad?limite=50
Auth: required
Response 200: [{ fecha, actor, accion, referencia }]   // sin datos de clientas
```

### Tareas automáticas (crons)
```
GET  /crons                 -> { crons: [...], corridas: [...] }
POST /crons/{id}/probar     -> { id, estado: ok | salteado | error, resumen }   (la corre una vez, aunque esté apagada)
```

### Página web pública (sin login)
```
GET /                -> la web (con datos estructurados de Google: dirección, horario y precios)
GET /api/v1/publico  -> { servicios, packs, horario, pautas, contacto }   (nunca datos de clientas)
GET /panel           -> el panel de Antonela (pide login)
```

### Gift card con Mercado Pago (UJ-20, DEC-12)
```
GET  /api/v1/publico/regalo          -> { venta, modo, vigencia_meses, opciones: [{id, nombre, monto}] }   (sin login)
POST /api/v1/publico/regalo          <- { de, para, mensaje, opcion_id, contacto }  -> { url_pago, token }   (5 cada 10 min por IP)
GET  /api/v1/publico/regalo/{token}?pago=<id de MP>  -> { estado, de, para, mensaje, regalo, modo, codigo?, vence? }
GET|POST /api/v1/mp/aviso            // webhook de MP: se verifica el pago contra la API de MP; firma opcional
GET  /api/v1/giftcards               -> { estado, tarjetas, servicios }        (login)
PUT  /api/v1/giftcards/ajustes       <- { opciones: [{tipo: monto|servicio, nombre, monto}], vigencia_meses, modo }  (login)
POST /api/v1/giftcards/{id}/canjear  (login; solo si está pagada)
```

### WhatsApp (M2)
```
GET  /whatsapp/webhook   // verificación de Meta
POST /whatsapp/webhook   // mensajes entrantes; firma validada
```

### Voz a texto (UJ-21, DEC-13) — solo con login
```
GET  /api/v1/voz          // { conectada, max_segundos, max_bytes }
POST /api/v1/voz/texto    // cuerpo = el audio crudo (Content-Type audio/webm | audio/mp4 | audio/ogg | ...)
                          // 200 { texto } · 400 audio no válido · 409 voz_sin_conectar · 413 audio_largo
                          // 422 sin_texto · 429 muchos_audios · 502 voz (proveedor caído, sin detalles)
```
- El audio no se guarda ni se registra: se pasa a texto y se descarta. Máximo 2 MB (un minuto); tope de 60 audios por hora.

### Placas del carrusel (UJ-17) — solo con login
```
GET  /api/v1/contenido/{aprobacion_id}            // { formato, titulo, placas: [{ n, titulo }], foto: "/web/fotos/x.jpg" | null }
GET  /api/v1/contenido/{aprobacion_id}/placas/{n}  // image/png 1080x1350 · 404 si no existe
```
- Solo publicaciones de Instagram (nunca mensajes a clientas). Se dibujan al pedirlas; no se guardan archivos.
