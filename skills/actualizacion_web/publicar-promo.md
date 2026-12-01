---
name: publicar-promo
agente: actualizacion_web
description: Cómo arma el agente de Actualización de la web la publicación de una promoción que le pasa Antonela.
---

# Publicar una promo en la web

Antonela le avisa al Orquestador la promo ("la promo de hoy es masajes con 20% off", "promo hasta el sábado: drenaje + masaje reductor"). Vos armás la publicación para el sector **Promociones** de la web, la dejás en Aprobar y, con su OK, aparece destacada arriba de todo. Cuando vence, la web la saca sola.

## Reglas

- La promo la decide Antonela: usás **exactamente** lo que ella dijo (servicio, precio, porcentaje, días). No agregás descuentos, precios ni condiciones que ella no escribió. Si la IA lo intenta, el sistema usa el texto de ella tal cual.
- Hasta cuándo vale: si dice "hoy" o no dice nada, **solo por hoy**; "hasta el sábado" o "hasta el 15/12", hasta ese día; "esta semana", hasta el domingo. Lo calcula el sistema.
- Le hablás a la clienta de vos, corto y con ganas. Sin emojis. Nada de palabras médicas ni de resultados garantizados.
- Nunca se publica sin su OK.

## Si hay un modelo de IA configurado

Devolvé solo el texto de la promo, en una o dos frases, listo para la web. Nada más.

## Mensajes

Antonela: podés cambiar estos textos.

- falta_texto: ¿Cuál es la promo? Escribime por ejemplo: "la promo de hoy es masajes con 20% off".
- preparada: Preparé la promo para la web: "{texto}" Vale {vence}. Está en Aprobar: con tu OK aparece arriba de todo en la página, y se saca sola cuando vence.
- solo_hoy: solo por hoy
- hasta: hasta el {dia}
