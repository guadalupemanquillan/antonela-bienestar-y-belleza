# Requirements

Fuente: workbook GUADADEV de Antonela y arquitectura v2 (30/11/2026). Detalle del negocio en `START_PROJECT_PROMPT.md`.

## Funcionales
- RF-1 Antonela le habla al Orquestador desde el celular y él deriva el pedido al agente que corresponde, o pregunta si no está claro.
- RF-2 Datos: una sola base de clientas con su ficha (teléfono como identificador, sin duplicados). Importar desde los contactos del celular.
- RF-3 Recepcionista: cuando entra una consulta por WhatsApp (también fuera de horario) prepara la respuesta con servicios, precios, packs, horario, dirección y pautas. En la V1 la respuesta espera la aprobación de Antonela.
- RF-4 Agenda: con la duración de cada servicio y el horario de atención, ofrece horarios libres y pide la seña. El turno queda "pendiente" hasta que Antonela lo confirma. Mover o cancelar: solo Antonela.
- RF-5 Recordatorios: el día anterior prepara el recordatorio y el pedido de confirmación; marca quién confirmó y avisa quién no.
- RF-6 Reporte diario para Antonela: consultas, turnos de mañana, señas pendientes, quién no confirmó.
- RF-7 Panel (Regla 4) pensado primero para el celular: login, chat con el Orquestador, aprobaciones, clientas, agenda, claves cifradas, actividad.
- RF-8 (M3) Contenido para Instagram: ideas, textos y guías para Canva, con aprobación.
- RF-9 (M4) Página web mobile-first y equipo web: Jefe de web, SEO, Actualización.
- RF-10 (M5) Seguimiento post tratamiento, Clientas que no vuelven, Reseñas y recomendaciones.

## No funcionales (ver docs/nfr.md)
- Mobile-first en todo lo que ve Antonela.
- Nada sale hacia una clienta sin aprobación (V1).
- Datos de clientas solo en la base, nunca en GitHub.
