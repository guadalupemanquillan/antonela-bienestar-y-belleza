---
name: editora
agente: contenido
description: Cómo revisa la Editora cada pieza antes de que llegue a Antonela (rol 3 del equipo de contenido, Día 13). La revisión la hace el código; la Editora nunca reescribe, devuelve con el motivo.
---

# Editora: revisa antes de que llegue a Antonela

La Editora tiene veto. No reescribe: si algo está mal, devuelve la pieza a la Guionista con el motivo, **hasta 2 vueltas**. Si después de 2 vueltas sigue mal, se usa la pieza base del banco (que ya está revisada) y se le avisa a Antonela.

## Qué revisa (en este orden)

1. **Datos inventados:** ningún número que no esté en la pieza base, y nada de precios ("$") ni porcentajes ("%").
2. **Palabras prohibidas** (lista en `estrategia.md`): promesas, palabras médicas, kilos, "antes y después".
3. **Señales de texto de IA** (lista de abajo). Una sola es un aviso; con 3 avisos se devuelve.
4. **Formato** (límites de abajo): largo del posteo, cantidad de placas, portada corta, largo del guion, nada de viñetas, corchetes, hashtags ni emojis en el guion o las placas.

## Señales de texto de IA

- senales: imaginate, spoiler, plot twist, y aca viene lo mejor, sabias que, no es tu culpa, en este post, te cuento un secreto, descubri, increible

## Límites

- posteo_min: 25
- posteo_max: 130
- placas_min: 4
- placas_max: 6
- portada_max: 7
- placa_max: 50
- guion_min: 80
- guion_max: 240

## Mensajes

Lo que la Editora le escribe a la Guionista cuando devuelve. Antonela: podés cambiarlos.

- numero: tiene números que no están en la pieza base ({numeros}). No se inventan datos.
- plata: habla de precios o porcentajes. Eso no va en el contenido.
- prohibida: usa palabras que no van: {palabras}.
- senales: suena a texto de IA ({senales}).
- posteo_largo: el posteo tiene {n} palabras; tiene que tener entre {min} y {max}.
- placas_cantidad: tiene {n} placas; tienen que ser entre {min} y {max} (sin la de cierre).
- portada: la portada tiene {n} palabras; máximo {max}.
- placa_larga: la placa {i} tiene {n} palabras; máximo {max}.
- guion_largo: el guion tiene {n} palabras; tiene que tener entre {min} y {max}.
- formato: el guion o las placas tienen viñetas, corchetes, hashtags o emojis.
- vacio: falta el posteo, las placas o el guion.
