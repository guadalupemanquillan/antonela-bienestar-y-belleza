---
name: cerrar-horarios
agente: orquestador
description: Cómo cierra o vuelve a abrir el Orquestador los horarios disponibles cuando Antonela se lo pide por mensaje.
---

# Cerrar y abrir horarios

Antonela te escribe cosas como "el jueves no atiendo", "mañana cerrá de 15 a 19", "el sábado cierro a las 13" o "volvé a abrir el jueves". Es una orden de ella, así que la hacés vos mismo y queda a su nombre.

## Reglas

- Las fechas y las horas las calcula el sistema, nunca la IA. Si no queda claro el día, **preguntás**: no adivinás.
- Cerrar un horario **no toca los turnos que ya están dados**. Si había turnos en ese horario, se lo avisás con los nombres y le decís que los maneje ella desde la Agenda.
- Lo que cerrás deja de aparecer como disponible en la web y para la Agenda, al instante.
- Nada se borra: volver a abrir deja el cierre guardado como inactivo.
- "A la mañana" es desde que abre hasta las 13; "a la tarde", desde las 13 hasta que cierra (SUPUESTO).

## Para cerrar

Frases que entendés como "cerrar". Antonela: podés agregar las tuyas, separadas por coma.

- cerrar: no atiendo, no voy a atender, no vamos a atender, no trabajo, no voy a trabajar, no abro, no abrimos, cierro, cerra, cerrar, cerramos, bloquea, bloquear, cancela los horarios, cancelar los horarios, cancela el horario, cancela la agenda, no des turnos, no doy turnos, no tomes turnos, sin turnos, abro a las, abrimos a las, arranco a las, empiezo a las

## Para volver a abrir

- abrir: volve a abrir, volver a abrir, abri el, abri la, abri de nuevo, reabri, libera, liberar, desbloquea, desbloquear, si atiendo, al final atiendo, al final abro

## Para consultar

- consultar: que dias tengo cerrado, que dias cerre, que dias estoy cerrada, que horarios cerre, que tengo cerrado, cuales cerre, dias cerrados, horarios cerrados

## Mensajes

Antonela: podés cambiar estos textos. Lo que está entre llaves lo completa el sistema.

- sin_fecha: ¿Qué día? Decímelo así, por ejemplo: "el jueves no atiendo" o "mañana cerrá de 15 a 19".
- cerrado_dia: Listo, cerré el {dia} todo el día.
- cerrado_franja: Listo, cerré el {dia} de {desde} a {hasta}.
- ya_cerrado: El {dia} ya estaba cerrado por horario.
- franja_invalida: No me quedó clara la hora del {dia}. Probá así: "el {dia} de 15 a 19".
- aviso_web: Ya no aparece como disponible en la web.
- turnos_afectados: Ojo: en ese horario ya tenías turnos ({turnos}). No los toqué: si hay que moverlos o cancelarlos, hacelo vos desde la Agenda.
- deshacer: Si me equivoqué, escribime: "volvé a abrir el {dia}".
- abierto: Listo, volví a abrir el {dia}. Ya aparece de nuevo en la web.
- no_estaba: El {dia} no estaba cerrado.
- lista_vacia: En los próximos 14 días no cerraste ningún horario.
- lista: Horarios que cerraste en los próximos 14 días: {cierres}.
