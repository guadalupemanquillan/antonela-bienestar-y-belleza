# Agent System Design: Bienestar y belleza

> Armado con `/init-agent-system` a partir del workbook de Antonela y la arquitectura v2 (30/11/2026). Lo que dice SUPUESTO hay que confirmarlo con Antonela (`planning/questions.md`).

## Org Chart

```
Antonela (desde el celular: aprueba mensajes y es la única que toca los turnos)
   |
Orquestador  (recibe, deriva, avisa y arma el reporte; NO hace el trabajo de otro)
   |-- Datos                          [M1, primero]  base única de clientas y fichas
   |-- Recepcionista de WhatsApp      [M1, primero]  contesta consultas (con aprobación)
   |-- Agenda de turnos               [M1]  horarios libres + seña; turno pendiente hasta que Antonela confirma
   |-- Recordatorios y confirmaciones [M1]  día anterior, confirma, avisa quién no
   |-- Contenido para Instagram       [M3]
   |-- Jefe de web                    [M4]  coordina a SEO y Actualización
   |     |-- SEO                      [M4]
   |     |-- Actualización de la web  [M4]
   |-- Seguimiento post tratamiento   [M5]
   |-- Clientas que no vuelven        [M5]
   |-- Reseñas y recomendaciones      [M5]
```

Los primeros: **Orquestador + Datos + Recepcionista**, después Agenda y Recordatorios. Fuera por ahora: Competencia, Finanzas, Ideas.

## Agents

| Agente | Rol (un proceso) | Memoria / DB | Integraciones | Modelo | Credencial | Permisos (lee / escribe / nunca) | Skills | Prioridad |
|---|---|---|---|---|---|---|---|---|
| Orquestador | Recibir y derivar; reporte diario | `actividad` | Panel (chat); WhatsApp (entrada, M2) | "rápido" vía adaptador | L3 | Lee: pedidos, skills, resumen de turnos. Escribe: `actividad`. Nunca: hacer el trabajo de otro, enviar, dar algo por aprobado | `derivar-pedidos`, `avisar-a-antonela`, `registrar-actividad`, `armar-reporte` | 1 |
| Datos | Base única de clientas | `clientas`, `fichas` | Supabase; importar contactos (archivo) | "rápido" | L3 | Lee/escribe: clientas y fichas. Nunca: borrar, guardar datos no permitidos, escribirle a una clienta | `guardar-clienta`, `importar-contactos`, `consultar-clientas`, `actualizar-ficha` | 1 |
| Recepcionista de WhatsApp | Contestar consultas | `servicios`, `pautas`, `preguntas_frecuentes` | WhatsApp API (M2) | "rápido" | L3 | Lee: servicios, pautas, FAQ. Escribe: borradores en `aprobaciones`. Nunca: enviar sin OK (V1), inventar precios, prometer descuentos fuera de los packs | `responder-consulta`, `explicar-pautas`, `pasar-a-antonela`, `pedir-aprobacion` | 1 |
| Agenda de turnos | Ofrecer horarios y pedir seña | `turnos`, `servicios`, `horario` | WhatsApp (M2) | código + "rápido" | L3 | Lee: turnos, horario. Escribe: turno `pendiente`. Nunca: confirmar, mover ni cancelar | `ofrecer-horarios`, `pedir-sena`, `crear-turno-pendiente` | 2 |
| Recordatorios y confirmaciones | Recordar y confirmar | `turnos` | WhatsApp (M2) | "rápido" | L3 | Lee: turnos de mañana. Escribe: confirmó la clienta. Nunca: cancelar ni cobrar | `recordar-turno`, `pedir-confirmacion`, `avisar-no-confirmados` | 2 |
| Equipo de contenido para Instagram (UJ-7, Día 13): Radar, Guionista, Editora, Diseñadora | Una publicación por día (carrusel o reel) con texto del posteo y guía para Canva o para grabar | `piezas_contenido` (para no repetir) + `aprobaciones` tipo `instagram` | Ninguna: Antonela copia y publica; Canva lo usa ella. Sin scraping de referentes por ahora | código (sin IA usa el banco) + "fuerte" vía adaptador | L3 | Lee: `skills/contenido/*` (banco salido del folleto). Escribe: borradores en Aprobar. Nunca: publicar, inventar precios, números, casos ni resultados, usar fotos de clientas | `estrategia`, `radar`, `guionista`, `editora`, `disenadora`, `contenido-del-dia`, `banco-de-piezas`, `criterio` | 3 |
| Jefe de web | Revisar la web y decir qué crear | `web_tareas` | la web | "fuerte" | L3 | Nunca: publicar cambios sin OK | se definen en M4 | 4 |
| SEO | Aparecer en Google (Trelew) | `web_tareas` | perfil de Google (a confirmar) | "intermedio" | L3 | Nunca: tocar la web sin OK | se definen en M4 | 4 |
| Actualización de la web | Web igual a la base | `servicios` | la web | "rápido" | L3 | Nunca: publicar sin OK | se definen en M4 | 4 |
| Seguimiento post tratamiento | Escribir después de la sesión | `turnos`, `fichas` | WhatsApp | "rápido" | L3 | Nunca: enviar sin OK | se definen en M5 | 5 |
| Clientas que no vuelven | Detectar e invitar | `clientas`, `turnos` | WhatsApp | "rápido" | L3 | Nunca: enviar sin OK, descuentos fuera de los packs | se definen en M5 | 5 |
| Reseñas y recomendaciones | Pedir reseñas y premiar recomendaciones | `clientas` | Google, Instagram | "rápido" | L3 | Nunca: enviar sin OK | se definen en M5 | 5 |

## Memory & Data per Agent
- **Todo lo exacto (clientas, fichas, turnos, señas, servicios, pautas)** = relacional en **Supabase** (regla del programa). Mientras no tenga cuenta: SQLite local con la misma estructura.
- **Instrucciones de cada agente:** skills en markdown, `skills/<agente>/`. Antonela las puede leer.
- **Conocimiento del negocio:** `START_PROJECT_PROMPT.md` (después, `Contexto/perfil-antonela.md`).
- **Base vectorial: NO hace falta.** Son pocos datos y exactos.

## Model Provider Layer (Rule 9)
Adaptador único `backend/app/llm.py` + `config/agents.json`. Por defecto `mock` (gratis, para probar). Proveedor real: PENDIENTE (presupuesto: más de USD 100 por mes).

## Quality & Guardrails
- El código calcula horarios, duraciones y estados; la IA solo redacta y entiende pedidos.
- Toda salida hacia una clienta pasa por la cola de aprobaciones (V1).
- Solo Antonela cambia el estado de un turno (confirmar, mover, cancelar).
- No inventar precios ni pautas: salen de la base.

## Channels & Runtime
- **Antonela:** panel web pensado para el celular (chat, aprobaciones, agenda). Avisos: SUPUESTO el panel; Telegram o WhatsApp aparte, a definir.
- **Clientas:** WhatsApp de la estética (número nuevo, API de Meta) desde M2.
- **Runtime:** primero local para probar; después VPS de Hostinger con Docker + EasyPanel. Si se cae, los mensajes quedan en Meta y los datos en Supabase.
