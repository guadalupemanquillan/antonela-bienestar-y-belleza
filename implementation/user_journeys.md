# User Journeys

## M1 Turnos
- **UJ-1:** Antonela escribe en el chat del panel (celular) "¿qué turnos tengo mañana?" → el Orquestador deriva y responde. Si no entiende, pregunta. "Reporte" → consultas, turnos de mañana, señas pendientes, quién no confirmó.
- **UJ-2:** Antonela importa sus contactos (archivo exportado del celu) → Datos los guarda una sola vez y le dice cuántos entraron y cuántos estaban repetidos.
- **UJ-3:** entra una consulta ("¿cuánto sale masajes?") → la Recepcionista arma la respuesta con precio, packs y pautas, con su tono → aparece en Aprobaciones → Antonela aprueba o corrige.
- **UJ-4:** una clienta pide turno → la Agenda ofrece horarios libres según la duración del servicio y pide la seña → el turno queda "pendiente" → Antonela lo confirma desde el celular cuando llega la seña.
- **UJ-5:** el día anterior → Recordatorios prepara el mensaje y el pedido de confirmación → marca quién confirmó → avisa a Antonela quién no.

## M2 WhatsApp real
- **UJ-6:** lo mismo de UJ-3 a UJ-5, con mensajes reales por el número nuevo.

## M3 a M5
- **UJ-7** Contenido para Instagram (detalle abajo) · **UJ-8** Web + Actualización · **UJ-9** Jefe de web + SEO · **UJ-10** Seguimiento post tratamiento · **UJ-11** Clientas que no vuelven · **UJ-12** Reseñas y recomendaciones. Se detallan al llegar a cada milestone.

Cada journey: backend + pantalla en el celular + prueba con 3 pedidos reales.

## UJ-7: Equipo de contenido para Instagram (Día 13, adaptado) — aprobado por Guada el 01/12/2026

- **Qué hace Antonela:** en el Chat toca "Contenido de hoy" (o escribe "contenido de hoy", "un reel sobre drenaje", "otra idea para Instagram"). En Aprobar le aparece "Para Instagram": texto del posteo con cierre y hashtags, y las placas para Canva (carrusel) o el guion para grabar (reel), con la guía de su marca. Aprueba (se copia el texto del posteo) o corrige o descarta. Lo aprobado queda en "Listas para publicar en Instagram" para copiar y ver las placas. Ella publica.
- **Equipo:** Radar (elige tema del banco: formato del día, temporada, molde distinto, sin repetir las últimas 5), Guionista (sin IA usa el banco; con IA escribe una versión nueva), Editora (revisa con código; hasta 2 vueltas; si no pasa, banco y aviso), Diseñadora (guía de Canva o de grabación).
- **Reglas:** aprobar no publica. Sin precios, números, casos ni resultados que no estén en el banco (sale del folleto). Si hay 6 esperando, frena. Tarea `contenido_diario` lunes a sábado 8:00, APAGADA.
- **Pendiente para que mejore:** casos y opiniones de Antonela, 3 o 4 textos suyos, referentes (para que el Radar mire afuera), fotos del local y los equipos, llave de IA.
- **3 pruebas reales (Día 15):** 1) "Contenido de hoy" un martes → reel en Aprobar, se aprueba y se copia. 2) "un carrusel sobre criolipolisis" → carrusel con placas y guía de Canva. 3) Con llave de IA: "otra idea para Instagram" → versión nueva que pasa la Editora.

## UJ-15: "Mi estética" — Antonela ve a sus agentes trabajando (pedido de Guada, 01/12/2026, DEC-11)

- **Qué hace Antonela:** toca "Estética" en la barra de abajo. Ve su estética dibujada por salas (Recepción, Mesa de turnos, Estudio de contenido, Oficina de la web, Sala de clientas). Cada agente muestra si está trabajando ahora (latido verde), si hizo cosas hoy, si espera un pedido o si todavía no llega (los que faltan armar). Si le dejó algo para aprobar, lo dice. Al tocarlo se abre su ficha: qué hace, lo que nunca hace, lo que hizo hoy con la hora, y un botón para ir a Aprobar o al Chat. Se actualiza sola cada 30 segundos.
- **Datos:** `config/estetica.json` (salas y textos, editable) + `config/agents.json` + actividad, Aprobar y tareas automáticas de hoy. Solo lee.

## Lo que sigue (DEC-11, en este orden)
- **UJ-16 Mi biblioteca:** Antonela sube fotos, videos y notas desde el celular, con tema. Tipos y tamaño validados. Guardado permanente: VPS o Supabase Storage.
- **UJ-17 Diseñadora con imágenes:** arma las placas terminadas (1080 x 1350 y 1080 x 1920) con su fondo, colores, letras (archivos en el repo) y logo, usando las fotos de la biblioteca. 3 contenidos por día a Aprobar.
- **UJ-18 Editora de video:** vertical, marco de marca, título y cortes (ffmpeg en el VPS). Subtítulos cuando haya llave de IA.
- **UJ-19 Publicar en Instagram:** publica a horario fijo SOLO lo aprobado (API oficial de Meta, cuenta profesional + página de Facebook).
