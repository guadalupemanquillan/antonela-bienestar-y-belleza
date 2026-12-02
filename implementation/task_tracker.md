# Task Tracker

> Alcance actualizado el 30/11/2026 (pedido de Guada): se construyen **todos los agentes** y el sistema queda **operando solo** (crons, Día 21 del curso), siguiendo las guías del curso de Yami: Día 13 equipo de contenido, Día 14 canal, Día 15 agente operativo, Día 16 auditoría, Día 18 VPS, Día 21 crons. Marca de Antonela en el panel y en la web. Aprobado por Guada el 30/11/2026 (DEC-10).

| ID | Type | Name | Milestone | Status | Security Checked | Review Passed | Notes |
|----|------|------|-----------|--------|------------------|---------------|-------|
| IT-1 | IT | Adaptador de modelo (Regla 9) | M0 | completed | yes | no | `mock` por defecto; modelo por agente opcional |
| IT-2 | IT | Base de datos local con la estructura de Supabase | M0 | completed | yes | no | `schema.sql` + SQLite; turnos/señas/precios solo Antonela; sin borrar |
| IT-8 | IT | Cola de aprobaciones | M0 | completed | yes | no | Nada sale sin OK; no envía; decisión no se cambia |
| IT-13 | IT | Cargar lo que ya sabemos del negocio | M0 | completed | yes | no | 3 precios, packs, horario, pautas del workbook, folleto y equipos. Datos reales, no de ejemplo. Editable |
| IT-11 | IT | Agenda de tareas automáticas (crons) | M0 | completed | yes | no | Día 21. Cada cron con horario de Argentina, tope de gasto y aviso si falla. Arrancan APAGADOS |
| IT-5 | IT | API + login | M0 | completed | yes | no | JWT + bcrypt, rol admin, límite de intentos, sin DELETE |
| IT-6 | IT | Credenciales cifradas | M0 | completed | yes | no | Fernet con ENCRYPTION_KEY; nunca se devuelve el valor |
| IT-7 | IT | Panel mobile-first con su marca | M0 | completed | yes | no | Logo y colores de `style_guide.md`. Inicio, chat, aprobar, agenda, clientas, más |
| IT-12 | IT | Canal Telegram para Antonela | M0 | pending | no | no | Día 14. Avisos y aprobar con un botón desde el celu. Necesita el bot (Guada) |
| IT-3 | IT | Test de intercambio de proveedor | M0 | pending | no | no | Necesita la llave de IA |
| IT-4 | IT | Conexión con Supabase | M0 | pending | no | no | Cuenta de Guada/Antonela |
| UJ-1 | UJ | Antonela le pide algo al Orquestador desde el celular | M1 | completed | yes | no | Chat del panel conectado al Orquestador; reporte en Inicio. Por Telegram: IT-12 |
| UJ-2 | UJ | Datos: cargar e importar sus clientas | M1 | pending | no | no | Contactos del celu → base; sin duplicados |
| UJ-3 | UJ | Recepcionista: prepara la respuesta a cada consulta | M1 | pending | no | no | Precios, packs, pautas, folleto y equipos. Antonela aprueba |
| UJ-4 | UJ | Agenda: horarios libres + seña, turno pendiente | M1 | pending | no | no | 60 min por defecto. Solo Antonela confirma |
| UJ-5 | UJ | Recordatorios: día anterior y confirmación | M1 | pending | no | no | Cron diario. Avisa quién no confirmó |
| IT-9 | IT | Conexión WhatsApp API (número nuevo) | M2 | blocked | no | no | Chip nuevo + verificación de Meta + servidor |
| UJ-6 | UJ | Todo lo anterior por WhatsApp real | M2 | blocked | no | no | Depende de IT-9 |
| UJ-7 | UJ | Equipo de contenido para Instagram | M3 | completed | yes | no | Día 13: Radar, Guionista, Editora, Diseñadora (adaptado). Desde UJ-17: 3 publicaciones por día en Aprobar ("Para Instagram"), aprobar copia el texto y no publica. Banco de 12 piezas del folleto. Cron `contenido_diario` apagado. Falta: llave de IA y 3 pruebas reales con Antonela |
| UJ-8 | UJ | Página web mobile-first con su marca + Actualización | M4 | in_progress | yes | no | Web hecha (en `/`, datos en vivo, SEO local). Agente de Actualización hecho (novedades con aprobación). Falta: dominio, fotos reales, WhatsApp nuevo. Publicada en Render como link de prueba |
| UJ-20 | UJ | Gift card desde la web con Mercado Pago | M4 | in_progress | yes | no | DEC-12. Hecho con MP simulado (156 pruebas, 375 px). Falta: prueba con claves y tarjetas de prueba de MP en Render; para cobrar de verdad, base fija + claves reales de Antonela + valores y vigencia |
| UJ-9 | UJ | Jefe de web y SEO (Trelew, Google Maps) | M4 | completed | yes | no | Revisión semanal (cron apagado), SEO local en la web, guía de Google Maps en `skills/jefe_web/seo-local-trelew.md` |
| UJ-13 | UJ | Antonela cierra o abre horarios por chat y la web se actualiza | M4 | completed | yes | no | Skill `cerrar-horarios`; no toca turnos dados, avisa |
| UJ-14 | UJ | Promociones del día en la web, pedidas por chat | M4 | completed | yes | no | Skill `publicar-promo`; con OK; se van solas al vencer |
| UJ-15 | UJ | "Mi estética": los agentes trabajando en el panel | M3 | completed | yes | no | Pedido de Guada (DEC-11). Pestaña Estética: salas, estado, ficha con lo que hizo hoy. `config/estetica.json` |
| UJ-21 | UJ | Antonela le habla al Orquestador (micrófono del chat) | M1 | completed | yes | no | DEC-13. ElevenLabs Scribe v3 por el adaptador `backend/app/voz.py` + `config/voz.json`. Llave `VOZ_API_KEY` en Más → Claves. Audio no se guarda. Probado con ElevenLabs simulado (172 pruebas, 375 px). Falta: prueba con la llave real en un celular |
| UJ-16 | UJ | Mi biblioteca: fotos, videos y notas | M3 | pending | no | no | DEC-11. Guardado permanente: VPS o Supabase Storage (en Render gratis se borra) |
| UJ-17 | UJ | Diseñadora con imágenes de su marca, 3 por día | M3 | completed | yes | no | DEC-11, plan aprobado por Guada el 01/12. "Contenido de hoy" = 3 publicaciones con temas distintos (carrusel, reel de texto, video hablado), cada una en Aprobar. Placas PNG 1080x1350 con el estilo de la web (degradé + aurora + vidrio), logo y foto real; descargables desde el celu con login. `backend/app/placas.py`, `config/marca.json`, fuentes OFL en `backend/app/marca/fuentes/`. 185 pruebas. Falta: fotos de la biblioteca (UJ-16) y video del reel de texto (UJ-18) |
| UJ-18 | UJ | Editora de video para Instagram | M3 | blocked | no | no | DEC-11. Necesita el VPS (ffmpeg). Subtítulos con llave de IA |
| UJ-19 | UJ | Publicar en Instagram solo lo aprobado | M3 | blocked | no | no | DEC-11. Necesita Instagram profesional + página de Facebook + permiso de Meta |
| UJ-10 | UJ | Seguimiento post tratamiento | M5 | pending | no | no | Cron después de cada turno |
| UJ-11 | UJ | Clientas que no vuelven | M5 | pending | no | no | Cron semanal; 30 días por defecto |
| UJ-12 | UJ | Reseñas y recomendaciones | M5 | pending | no | no | |
| IT-10 | IT | Docker + VPS Hostinger | M6 | in_progress | yes | no | Link de prueba en Render andando (01/12): https://antonela-bienestar-y-belleza-aqwe.onrender.com (web) y /panel. Falta: VPS + base real, dominio |
| IT-14 | IT | Encender los crons: "Opera solo" | M6 | pending | no | no | Día 21. Uno por uno, después de 3 pruebas reales cada uno |
| IT-15 | IT | Auditoría / chequeo de salud | M6 | pending | no | no | Día 16 |

## Milestones
- **M0 Base:** IT-1, IT-2, IT-8, IT-13, IT-11, IT-5, IT-6, IT-7, IT-12 (IT-3 e IT-4 cuando haya cuentas).
- **M1 Turnos:** UJ-1 a UJ-5.
- **M2 WhatsApp real:** IT-9, UJ-6.
- **M3 Contenido:** UJ-7, UJ-15 a UJ-19. **M4 Web:** UJ-8, UJ-9, UJ-13, UJ-14, UJ-20. **M5 Fidelización:** UJ-10 a UJ-12.
- **M6 Opera solo:** IT-10, IT-14, IT-15.

Correr `/review` al cerrar cada milestone. Cada agente se prueba con 3 pedidos reales antes de pasar al siguiente (regla del curso, Día 15).

## Status Values
`pending` / `in_progress` / `completed` / `blocked`
