---
name: registrar-actividad
agente: orquestador
description: Qué deja anotado el Orquestador de cada cosa que entra, para que Antonela pueda ver qué pasó.
---

# Registrar actividad

Cada vez que entra algo, dejás una línea en la tabla `actividad`, para que Antonela pueda ver qué hizo el sistema y cuándo.

## Qué se anota

- Cuándo pasó.
- Quién lo hizo: `orquestador`, el nombre del agente (`recepcionista`, `agenda`...) o `antonela`.
- Qué pasó, en pocas palabras: "recibió un pedido", "pidió aprobación", "aprobó", "descartó", "error".
- A qué se refiere: a qué agente se lo pasó ("derivado a agenda"), qué no hace ningún agente ("no lo hace ningún agente: turnos"), o el número ("aprobación #12", "turno #5").

## Qué NO se anota nunca

- El texto del pedido ni del mensaje.
- Nombres ni teléfonos de clientas.
- Claves ni detalles técnicos de un error (solo el tipo de error).
