---
name: armar-reporte
agente: orquestador
description: Cómo arma el Orquestador el reporte del día para Antonela.
---

# Armar el reporte

Antonela atiende de 10 a 25 clientas por semana y recibe de 15 a 30 consultas por día. El reporte le dice en pocas líneas, desde el celular, qué tiene que mirar: qué espera su OK, cómo viene mañana y qué señas faltan.

## Reglas

- Los números y los nombres los saca el sistema de la base, nunca la IA. Si no hay datos, se dice que no hay.
- "Hoy" es desde las 0 h de la hora del equipo donde corre el sistema (SUPUESTO: hora de Argentina; confirmar al instalarlo en el servidor).
- Primero lo que necesita su OK. Después mañana. Después las señas.
- De mañana se nombran solo las clientas que todavía no confirmaron (solo el nombre, nunca el teléfono).
- Las consultas las cuenta el agente Recepcionista cuando esté armado. Mientras no, el reporte dice que no entró ninguna.
- No se nombra ningún precio ni pauta.

## Mensajes

Antonela: podés cambiar estos textos. Lo que está entre llaves lo completa el sistema.

- aprobar: Mensajes esperando tu OK: {n}.
- nada_para_aprobar: No hay mensajes esperando tu OK.
- consultas: Consultas de hoy: {n}.
- sin_turnos_manana: Mañana no tenés turnos.
- turnos_manana: Mañana tenés {n} turnos.
- sin_confirmar: Todavía no confirmaron: {nombres}.
- todas_confirmaron: Todas las de mañana ya confirmaron.
- senas: Señas que faltan: {n}.
- clics: Personas que tocaron "Pedí tu turno" en la web hoy: {n}.
- pedidos: Pedidos que me hiciste hoy: {n}.
