# Decision Log

### DEC-01: Primero los turnos
- **Date:** 2026-11-30. **Context:** en el workbook, Antonela dice que lo que más le cuesta es recordar turnos, contestar fuera de horario y que las clientas no respetan sus turnos ni señan. **Decision:** la V1 es Orquestador + Datos + Recepcionista + Agenda + Recordatorios. **Consequences:** contenido, web y fidelización vienen después.

### DEC-02: Supabase, con base local mientras tanto
- **Date:** 2026-11-30. **Context:** regla del programa. **Decision:** misma estructura en SQLite local y en Supabase. **Rejected:** seguir con agenda de papel y contactos del celu; Google Calendar como base (no lo usa hoy). **Consequences:** se prueba desde el día 1; conectar Supabase no toca los agentes.

### DEC-03: Solo Antonela toca los turnos
- **Date:** 2026-11-30. **Context:** lo marcó en el workbook (nunca confirmar, mover ni cancelar sin ella). **Decision:** los agentes solo crean turnos "pendientes"; el cambio de estado está bloqueado en código para todos menos ella.

### DEC-04: El sistema no toca plata
- **Date:** 2026-11-30. **Decision:** para la seña, el agente le pasa a la clienta el alias o link que Antonela cargó; ella marca la seña como recibida. **Rejected:** cobrar o verificar pagos automáticamente en la V1.

### DEC-05: Todo desde el celular
- **Date:** 2026-11-30. **Context:** Guada pidió que el sistema y la web se manejen desde el teléfono. **Decision:** panel y web mobile-first; aprobaciones y avisos al celular. **Consequences:** cada pantalla se prueba primero en tamaño celular.

### DEC-06: Equipo web de 3 agentes
- **Date:** 2026-11-30. **Context:** pedido de Guada: una web profesional, activa y siempre actualizada. **Decision:** Jefe de web (revisa y dice qué crear), SEO (Google y Google Maps en Trelew) y Actualización (web igual a la base). **Consequences:** primero se crea la página (M4).

### DEC-07: Adaptador de modelo propio, `mock` por defecto
- **Date:** 2026-11-30. **Decision:** `llm.py` con `provider/model/base_url`. **Rationale:** Regla 9; se prueba sin gastar. **Rejected:** SDK de un proveedor directo.

### DEC-08: Aprobación antes de salir
- **Date:** 2026-11-30. **Decision:** en la V1 todo mensaje a una clienta pasa por la cola de aprobaciones. Cuando Antonela confíe, puede decidir qué respuestas salen solas.

### DEC-09: El Orquestador frena lo que no hace ningún agente
- **Date:** 2026-11-30. **Context:** solo Antonela confirma, mueve o cancela turnos y marca señas; el sistema no toca plata; nada se borra. **Decision:** antes de derivar, el Orquestador busca esos pedidos (lista en `skills/orquestador/derivar-pedidos.md`) y le contesta a Antonela que eso lo hace ella o que el sistema no lo hace, sin pasárselo a nadie. Además, la base lo bloquea en código. **Consequences:** doble seguro: aunque un agente lo intentara, la base no lo deja.

### DEC-10: Toda la maquinaria y "opera solo" (APROBADA por Guada el 30/11/2026)
- **Date:** 2026-11-30. **Context:** Guada pide dejarle a Antonela todos los agentes armados, 100% automatizado según las guías del curso de Yami, con su marca, y preguntarle a Antonela solo lo imprescindible. **Decision:** se construyen los 12 agentes, un panel y una web con su logo, avisos por Telegram y crons (Día 21). Lo que ya sabemos se carga en la base; lo que falta va con un supuesto editable (`planning/questions.md`). **Lo que no cambia:** las guías del curso (Días 13 y 15) dicen que "todo lo que sale hacia afuera pasa por la cola de aprobación, sin excepción" y que los crons quedan apagados hasta probarlos; además, Antonela pidió que nadie confirme, mueva ni cancele turnos sin ella. Por eso "100% automático" = el sistema trabaja solo las 24 h y prepara todo, y Antonela solo toca "Aprobar" desde el celular. **Consequences:** a pedido de Guada, se puede sumar después una lista de respuestas que salen solas (horario, dirección, cómo llegar), como ya preveía DEC-08.

### DEC-11: Instagram con fotos, videos y publicación automática, pero solo lo aprobado (APROBADA por Guada el 01/12/2026)
- **Date:** 2026-12-01. **Context:** Guada pide sumar al panel una estética virtual con los agentes trabajando, una biblioteca donde Antonela suba fotos, videos e info, una Diseñadora que arme al menos 3 contenidos por día con la marca (mismo fondo y colores que la web y el panel), un agente que edite los videos para Instagram y otro que publique todos los días. **Decision:** se arma en este orden: 1) "Mi estética" (hecho), 2) biblioteca, 3) imágenes con la marca, 3 por día, 4) videos, 5) publicación automática. **La publicación automática publica solo lo que Antonela aprobó** (por ejemplo, aprueba a la noche los 3 del día siguiente); si no aprobó nada, ese día no se publica (regla del curso: lo que sale hacia afuera pasa por la cola). **Consequences:** la biblioteca necesita guardado permanente (VPS o Supabase Storage: en Render gratis se borra al reiniciar); los videos necesitan el VPS (ffmpeg es pesado); publicar necesita Instagram profesional conectado a una página de Facebook y el permiso de Meta.

### DEC-12: La gift card se cobra con Mercado Pago, pero el sistema nunca devuelve ni mueve plata (APROBADA por Guada el 01/12/2026)
- **Date:** 2026-12-01. **Context:** Guada pide que una clienta pueda comprar una gift card desde la web y pagarla con Mercado Pago, en modo prueba, y que Antonela lo conecte después desde el panel sin tocar código. Hasta ahora la regla era "no se toca plata". **Decision:** el sistema **cobra a través de Mercado Pago Checkout Pro**: la clienta paga en la página de MP (el sistema nunca ve datos de tarjeta) y **la plata va directo a la cuenta de Antonela**. La gift card pasa a "pagada" **solo después de preguntarle a MP por ese pago** (aprobado, mismo monto, en pesos, con nuestra referencia y de la misma cuenta); un aviso falso o repetido no cambia nada. El monto sale siempre de la lista que carga Antonela, nunca del navegador. **Lo que no cambia:** el sistema **nunca devuelve ni mueve plata solo** (no hay función para reintegrar, transferir ni volver a cobrar; una prueba lo vigila). Un arrepentimiento o una devolución los resuelve Antonela desde su Mercado Pago. Mostrarle a la compradora su propia gift card al volver de MP no es un mensaje saliente: no pasa por la cola de aprobación. **Consequences:** las claves de MP son nivel 3 (Más → Claves, cifradas): `MP_ACCESS_TOKEN_PRUEBA`, `MP_ACCESS_TOKEN` (real) y, opcional, `MP_WEBHOOK_SECRET` (firma de los avisos). El modo **real** solo se puede prender con `BASE_FIJA=1` en el servidor (VPS o Supabase): en Render gratis la base se borra con cada reinicio y se perderían gift cards pagadas. Las señas de los turnos van a usar el mismo Mercado Pago, con el agente de Agenda (UJ-4).
