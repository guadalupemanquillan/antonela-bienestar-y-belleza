# Skills Inventory

Regla del programa: cada agente lleva sus skills en `skills/<agente>/`, aunque parezca que no hacen falta.

| Agente | Skills | Estado |
|---|---|---|
| Orquestador | `derivar-pedidos`, `avisar-a-antonela`, `registrar-actividad`, `armar-reporte` | planificadas (M0/M1) |
| Datos | `guardar-clienta`, `importar-contactos`, `consultar-clientas`, `actualizar-ficha` | planificadas (M1) |
| Recepcionista de WhatsApp | `responder-consulta`, `explicar-pautas`, `pasar-a-antonela`, `pedir-aprobacion` | planificadas (M1) |
| Agenda de turnos | `ofrecer-horarios`, `pedir-sena`, `crear-turno-pendiente` | planificadas (M1) |
| Recordatorios y confirmaciones | `recordar-turno`, `pedir-confirmacion`, `avisar-no-confirmados` | planificadas (M1) |
| Contenido, equipo web, fidelización | se definen al llegar a M3, M4 y M5 | pendientes |

Skill para guiar a Antonela (de vos, un paso por vez, desde el celular): `.claude/skills/guia-antonela/` (a crear en la ejecución).

No se instaló ninguna skill de terceros. Antes de instalar una, revisarla.
