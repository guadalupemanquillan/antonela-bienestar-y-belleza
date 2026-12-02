# Data Model (Supabase; SQLite local con la misma estructura)

Estructura exacta: `backend/supabase/schema.sql` (Supabase) y `backend/app/storage.py` (local). No hay función para borrar en ninguna de las dos.

| Tabla | Qué guarda | Notas |
|---|---|---|
| `clientas` | nombre, teléfono, `telefono_clave` (único, para no repetir), origen, fecha de alta, última visita | No se borra |
| `fichas` | clienta (una por clienta), tratamientos, notas | Campos a definir con Antonela (pregunta 5); nada de salud por ahora |
| `servicios` | nombre (único), precio, duración en minutos, cada cuánto volver, activo | Precios del workbook; duración PENDIENTE (pregunta 2). Solo Antonela los carga. Para sacarlo: activo = no |
| `packs` | servicio, sesiones (4 u 8), descuento (%), activo | |
| `pautas` | tema (seña, cancelación, cambios, llegadas tarde, otra) y texto | PENDIENTE que Antonela las escriba (pregunta 1) |
| `horario` | día de la semana (0 = lunes) y horas | L a V 10 a 19, sábado 10 a 16 (se carga cuando ella lo confirme en el panel) |
| `turnos` | clienta, servicio, fecha y hora, estado (pendiente, confirmado, movido, cancelado, ausente), seña (pendiente, recibida), confirmó la clienta, quién lo creó | Los agentes solo crean `pendiente`. Solo Antonela cambia el estado y marca la seña (bloqueado en código) |
| `aprobaciones` | agente, clienta, tipo (mensaje, web, instagram), borrador, texto final (si lo corrigió), estado (esperando, aprobado, descartado), cuándo y quién decidió | Cola que ve en el celular. Solo Antonela decide. Una decisión no se cambia |
| `piezas_contenido` | fecha, tema, título, pilar, molde, formato (carrusel, reel), origen (banco, ia), aprobación | UJ-7. Lo que propuso el equipo de contenido, para no repetir temas. El estado sale de su aprobación |
| `actividad` | fecha, quién (agente o antonela), qué hizo, a qué se refiere | Sin nombres, teléfonos ni textos de mensajes |
| `ajustes` | clave y valor (JSON) | Lo que Antonela carga en el panel. Hoy: valores de la gift card, vigencia y modo (prueba/real) |
| `gift_cards` | código único, link secreto, de, para, mensaje, qué regala, monto, contacto de quien compra, modo, vigencia, estado (pendiente, pagada, canjeada, vencida), datos del pago en MP, fechas | UJ-20, DEC-12. Solo pasa a pagada después de verificar el pago con MP. Solo Antonela la marca canjeada. Vencida = pagada con la fecha pasada |
