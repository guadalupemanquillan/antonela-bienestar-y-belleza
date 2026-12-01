"""Agenda de tareas automáticas (IT-11, Día 21 del curso: "Opera solo").

- Las tareas están en config/crons.json, con hora de Argentina, días, destino y tope de gasto.
- Todas arrancan APAGADAS. Se prueban a mano (`correr(id, a_mano=True)`) y después se prenden.
- Cada corrida queda anotada (ok, salteado o error). Si una falla, queda en la actividad
  para avisarle a Antonela; la tarea siguiente sigue corriendo igual.
- Ninguna tarea manda mensajes: lo que prepara para una clienta va a la cola de aprobaciones.
- Una tarea cuyo agente todavía no está armado se saltea y se anota.
"""
import json
from datetime import datetime, timedelta, timezone
from pathlib import Path

from .config import ROOT

ARGENTINA = timezone(timedelta(hours=-3), "Argentina")


def ahora_argentina():
    return datetime.now(ARGENTINA)


def cargar_crons(ruta=None):
    ruta = Path(ruta) if ruta else ROOT / "config" / "crons.json"
    with open(ruta, encoding="utf-8") as f:
        return json.load(f)["crons"]


class AgendaAutomatica:
    def __init__(self, crons, almacen, tareas):
        """`tareas`: {cron_id: función(ahora) -> texto}. Las que no están = agente sin armar."""
        self.crons = {c["id"]: c for c in crons}
        self.almacen = almacen
        self.tareas = tareas

    def lista(self):
        return list(self.crons.values())

    def toca(self, cron, ahora):
        return (bool(cron.get("activo")) and ahora.weekday() in cron.get("dias", [])
                and ahora.strftime("%H:%M") == cron["hora"]
                and not self.almacen.ya_corrio(cron["id"], self._turno(ahora, cron)))

    def tick(self, ahora=None):
        """Corre las tareas prendidas a las que les toca ahora. Devuelve [(id, estado)]."""
        ahora = ahora or ahora_argentina()
        hechas = []
        for cron in self.crons.values():
            if self.toca(cron, ahora):
                hechas.append((cron["id"], self.correr(cron["id"], ahora)[0]))
        return hechas

    def correr(self, cron_id, ahora=None, a_mano=False):
        """Corre una tarea (aunque esté apagada si es a mano, para probarla). Devuelve (estado, resumen)."""
        if cron_id not in self.crons:
            raise KeyError("No existe la tarea %s" % cron_id)
        cron = self.crons[cron_id]
        ahora = ahora or ahora_argentina()
        tarea = self.tareas.get(cron_id)
        if tarea is None:
            estado, resumen = "salteado", "el agente %s todavía no está armado" % cron["agente"]
        else:
            try:
                estado, resumen = "ok", tarea(ahora) or ""
            except Exception as e:   # sin detalles: pueden traer datos
                estado, resumen = "error", type(e).__name__
                self.almacen.registrar_actividad("sistema", "falló una tarea automática", cron_id)
        self.almacen.registrar_corrida(cron_id, self._turno(ahora, cron), estado, resumen, a_mano)
        return estado, resumen

    @staticmethod
    def _turno(ahora, cron):
        return "%s %s" % (ahora.strftime("%Y-%m-%d"), cron["hora"])


def tareas_del_sistema(orquestador):
    """Las tareas que ya tienen agente armado. Se suman a medida que se arma cada agente."""
    tareas = {"reporte_diario": lambda ahora: orquestador.armar_reporte(ahora)}
    jefe = orquestador.especialistas.get("jefe_web")
    if jefe:
        tareas["jefe_web_semanal"] = jefe.revisar
    contenido = orquestador.especialistas.get("contenido")
    if contenido:
        tareas["contenido_diario"] = contenido.tarea_diaria
    return tareas
