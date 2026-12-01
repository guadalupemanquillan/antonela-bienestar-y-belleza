"""Línea de comandos para probar el sistema (desde la carpeta backend/):

  python -m app.cli pedir "¿qué turnos tengo mañana?"
  python -m app.cli reporte
  python -m app.cli actividad
  python -m app.cli cargar-negocio          (precios, packs, horario y pautas que ya sabemos)
  python -m app.cli crons                   (lista de tareas automáticas y si están prendidas)
  python -m app.cli correr-cron reporte_diario   (probar una tarea a mano)
  python -m app.cli crons-servir            (deja corriendo las tareas prendidas; Ctrl+C para cortar)

En la Mac o Linux puede ser `python3` en vez de `python`.
"""
import argparse
import sys
import time

from .config import load_config, modelo_de
from .crons import AgendaAutomatica, cargar_crons, tareas_del_sistema
from .llm import LLM
from .negocio import cargar_negocio
from .orchestrator import NO_LO_HACE, REPORTE, Orquestador
from .storage import AlmacenError, crear_almacen

DIAS = "LMMJVSD"


def _preparar_salida():
    for flujo in (sys.stdout, sys.stderr):
        try:
            flujo.reconfigure(encoding="utf-8", errors="replace")
        except (AttributeError, ValueError):
            pass


def main(argv=None):
    _preparar_salida()
    ap = argparse.ArgumentParser(prog="bienestar", description="Sistema de agentes de Bienestar y belleza")
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("pedir", help="Pedirle algo al Orquestador").add_argument("texto")
    sub.add_parser("reporte", help="Ver el reporte de hoy")
    sub.add_parser("actividad", help="Ver lo último que hizo el sistema")
    sub.add_parser("cargar-negocio", help="Cargar precios, packs, horario y pautas conocidos")
    sub.add_parser("crons", help="Ver las tareas automáticas")
    sub.add_parser("correr-cron", help="Probar una tarea automática a mano").add_argument("id")
    sub.add_parser("crons-servir", help="Dejar corriendo las tareas prendidas")
    a = ap.parse_args(argv)

    cfg = load_config()
    try:
        almacen = crear_almacen(cfg)
    except AlmacenError as e:
        print(str(e))
        return 1
    try:
        orq = Orquestador(cfg, LLM(modelo_de(cfg, "orquestador")), almacen)
        agenda = AgendaAutomatica(cargar_crons(), almacen, tareas_del_sistema(orq))
        print("(base: %s)\n" % ("local, en tu compu" if almacen.nombre == "local" else almacen.nombre))

        if a.cmd == "pedir":
            agente, respuesta = orq.atender(a.texto[:1000])
            if agente == REPORTE:
                print("[El Orquestador armó el reporte]\n")
            elif agente == NO_LO_HACE:
                print("[El Orquestador no se lo pasó a nadie]\n")
            elif agente:
                print("[El Orquestador se lo pasó a: %s]\n"
                      % cfg["agents"].get(agente, {}).get("nombre_visible", agente))
            print(respuesta)
        elif a.cmd == "reporte":
            print(orq.armar_reporte())
        elif a.cmd == "actividad":
            filas = almacen.actividad()
            if not filas:
                print("Todavía no hay actividad.")
            for f in filas:
                print("%(fecha)s | %(actor)s | %(accion)s | %(referencia)s" % f)
        elif a.cmd == "cargar-negocio":
            hecho = cargar_negocio(almacen)
            if not any(hecho.values()):
                print("Ya estaba todo cargado. No cambié nada.")
            else:
                print("Cargué: %(servicios)d servicios, %(packs)d packs, %(horario)d días de horario "
                      "y %(pautas)d pautas." % hecho)
        elif a.cmd == "crons":
            for c in agenda.lista():
                dias = "".join(DIAS[d] for d in c["dias"])
                print("%-22s %s %-7s %-9s %s" % (c["id"], c["hora"], dias,
                                                  "PRENDIDA" if c["activo"] else "apagada", c["tarea"]))
        elif a.cmd == "correr-cron":
            try:
                estado, resumen = agenda.correr(a.id, a_mano=True)
            except KeyError:
                print("No existe esa tarea. Mirá la lista con: python -m app.cli crons")
                return 1
            print("[%s] %s" % (estado, a.id))
            if resumen:
                print(resumen)
        elif a.cmd == "crons-servir":
            prendidas = [c["id"] for c in agenda.lista() if c["activo"]]
            print("Tareas prendidas: %s" % (", ".join(prendidas) or "ninguna (están todas apagadas)"))
            print("Corriendo. Ctrl+C para cortar.")
            try:
                while True:
                    for id_, estado in agenda.tick():
                        print("[%s] %s" % (estado, id_))
                    time.sleep(20)
            except KeyboardInterrupt:
                print("Listo, corté.")
    finally:
        almacen.cerrar()
    return 0


if __name__ == "__main__":
    sys.exit(main())
