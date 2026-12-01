# Start Project

Este archivo describe el proyecto de Antonela, de la estética Bienestar y belleza. Se le entrega al asistente de IA para arrancar la planificación con `/init-agent-system`.

> **Fuentes:** el workbook GUADADEV que completó Antonela y la arquitectura v2 que le armó Guada (30/11/2026): `ArquitecturaBienestarYBelleza-v2.excalidraw`. Lo que dice PENDIENTE no se inventa: se le pregunta a Antonela.

> **Cómo hablarle a Antonela:** de vos, en criollo, simple y sin jerga técnica. Es principiante. Pasos cortos, uno por vez. Va a manejar casi todo desde el celular.

---

## Project Description

**Project Name**: Bienestar y belleza: sistema de agentes

**Project Type**: Sistema de agentes de IA (orquestador + especialistas), con panel de administración y página web. Todo pensado primero para el celular.

**Description**:
Antonela tiene una estética en Trelew (Chubut, Argentina), en Pellegrini 593, hace 3 a 5 años. Trabajan ella y 1 persona. Atiende de lunes a viernes de 10 a 19 h y los sábados de 10 a 16 h.

Servicios y precios actuales:
- Aparatología: $75.000
- Aparatología rostro: $65.000
- Masajes: $60.000
- Packs de 4 u 8 sesiones con 10% de descuento.

Siempre pide seña para reservar. Si una clienta cancela o no viene, pierde el turno y la seña.

Las clientas le llegan por recomendación (lo que más le trae), Instagram, WhatsApp y porque pasan por el local. Atiende de 10 a 25 clientas por semana y recibe de 15 a 30 consultas por día. Hoy da los turnos a mano por WhatsApp e Instagram y los anota en una agenda de papel. Tiene las clientas en los contactos del celular y las fichas en papel. Cobra en efectivo, por transferencia y por Mercado Pago. Usa Canva y WhatsApp. No tiene página web.

**El problema:** pasa más de 10 horas por semana contestando mensajes, también fuera de horario. Lo que más tiempo le lleva es recordar turnos, hacer contenido y contestar fuera de horario. Lo que le hace perder plata: clientas que no respetan sus turnos y los van cambiando. Si pudiera sacarse una tarea de encima: las redes y el contenido, y el orden de los turnos (que cumplan y que señen).

**Lo que quiere en 3 meses:** mejores redes, mejor atención y muchas más clientas.

**Agentes (arquitectura v2):**

- **Orquestador:** recibe los pedidos de Antonela, se los pasa al agente que corresponde y le avisa al celular qué hay para revisar o aprobar. No hace el trabajo de los otros agentes.

*Turnos y atención*
- **Recepcionista de WhatsApp:** contesta también fuera de horario (precios, servicios, packs, dónde queda), explica las pautas de la estética y le pasa a Antonela lo que haga falta.
- **Agenda de turnos:** reemplaza la agenda de papel. Ofrece los horarios libres y pide la seña. Antonela confirma, mueve o cancela: el agente nunca lo hace solo.
- **Recordatorios y confirmaciones:** recuerda el turno el día antes, pide que la clienta confirme, le recuerda las pautas y avisa a Antonela quién no confirmó.

*Que las clientas vuelvan y recomienden*
- **Seguimiento post tratamiento:** escribe después de cada sesión (cuidados, cómo se sintió) y lo anota en la ficha.
- **Clientas que no vuelven:** detecta a quien hace tiempo no viene y le ofrece volver (por ejemplo, con los packs). Antonela aprueba el mensaje.
- **Reseñas y recomendaciones:** pide reseñas en Google e Instagram y propone cómo premiar a quien recomienda.

*Contenido*
- **Contenido para Instagram:** ideas y textos para posteos y reels, diseños para armar en Canva. Antonela aprueba antes de publicar.

*Equipo web (para que la página sea profesional y esté siempre al día)*
- **Jefe de web:** revisa la página todas las semanas, le informa a Antonela qué conviene crear o cambiar y reparte el trabajo.
- **SEO:** que la encuentren en Google y Google Maps al buscar masajes o aparatología en Trelew; que la página cargue rápido en el celular.
- **Actualización de la web:** mantiene servicios, precios, packs y promos iguales a la base; suma fotos y novedades; botón para pedir turno por WhatsApp. Antonela aprueba cada cambio.

*Gestión*
- **Datos:** pasa a un solo lugar los contactos del celular y las fichas de papel. Ficha de cada clienta con tratamientos, turnos, señas y notas. Todos los agentes trabajan con esta base.

**Para más adelante (no los eligió en el workbook):** Competencia, Finanzas, Ideas para más clientas.

**Orden sugerido (a confirmar con Antonela):**
1. Datos + Recepcionista de WhatsApp + Agenda de turnos + Recordatorios (turnos ordenados y con seña).
2. Contenido para Instagram.
3. Equipo web: primero crear la página, después Jefe de web, SEO y Actualización.
4. Seguimiento post tratamiento, Clientas que no vuelven, Reseñas y recomendaciones.

**Skills de cada agente** (regla del programa: cada agente lleva sus skills en `skills/<agente>/`, aunque parezca que no hacen falta). Se definen en la planificación, empezando por las del Orquestador.

**Key Features**:
1. Antonela le habla al Orquestador desde el celular y él reparte el pedido.
2. Las consultas de WhatsApp se contestan también fuera de horario, con su tono.
3. Turnos ordenados: horarios libres, seña, recordatorio y confirmación.
4. Una sola base de clientas con su ficha.
5. Página web profesional, siempre actualizada y que aparezca en Google.
6. Panel de administración (obligatorio) pensado para el celular: claves cifradas, clientas, turnos, aprobaciones y actividad de los agentes.

**Users/Roles**:
- Antonela: dueña. Aprueba lo que sale y es la única que confirma, mueve o cancela turnos.
- La otra persona que trabaja en la estética: PENDIENTE saber si usa el sistema y qué puede ver.

**Tono con las clientas**: de vos, profesional, con algunos emojis. Mensaje real de ella: "Buenas tardes (nombre de la persona) cómo estás? Te dejo valores e información."

**Reglas duras** (todos los agentes):
- Nunca confirmar, mover ni cancelar un turno sin Antonela.
- Ningún mensaje ni publicación sale sin su OK (por lo menos al principio).
- Respetar siempre las pautas de la estética (seña obligatoria; si falta, pierde el turno y la seña). PENDIENTE: que Antonela las escriba completas.
- Pasarle la conversación a Antonela cuando haga falta.
- No inventar precios, servicios ni datos.

**Integrations**:
- **Supabase:** base de datos (regla del programa). Mientras no tenga cuenta, base local con la misma estructura.
- **WhatsApp Business Platform (API de Meta):** PENDIENTE un chip sin WhatsApp para verificar.
- **Instagram:** para contenido y consultas.
- **Google Maps / perfil de empresa en Google:** PENDIENTE saber si ya tiene.
- **Mercado Pago o transferencia para la seña:** PENDIENTE cómo cobra hoy (alias o link).
- **Canva:** ella arma los diseños.
- **Proveedor de IA:** PENDIENTE. Por el adaptador intercambiable (Regla 9).

**Constraints**:
- Todo se maneja desde el celular: panel y página web primero para teléfono.
- Base de datos: Supabase.
- Servidor: VPS de Hostinger, con Docker + EasyPanel.
- Presupuesto: más de USD 100 por mes en herramientas.
- Las cuentas y claves se piden recién cuando se construye la parte que las usa, de a una y con guía.

**PENDIENTE de Antonela:**
- Las pautas de la estética por escrito (seña, cancelaciones, llegadas tarde).
- Duración de cada servicio y cada cuánto conviene volver.
- Si tiene perfil en Google Maps.
- Cómo cobra la seña hoy.
- Qué datos van en la ficha de cada clienta.
- Fotos del local y de los tratamientos para la web.
- Chip sin WhatsApp para el número del sistema.
- Cuenta de GitHub.

---

## What Happens Next

1. The system enters Planning Mode
2. Requirements are analyzed, questions are asked
3. Architecture, stack, and user journeys are proposed
4. A plan is presented for your approval
5. Only after your approval does implementation begin
