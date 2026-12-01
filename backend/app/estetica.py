"""La estética virtual del panel ("Mi estética"): cada agente en su sala, con lo que hizo hoy.

Todo sale de datos reales: config/agents.json (quién está armado), config/estetica.json (salas y textos),
la actividad de hoy, la cola de Aprobar y las corridas de las tareas automáticas.
Solo lee. La actividad nunca tiene datos de clientas (ver storage.py).
"""
from datetime import datetime, timedelta

from .config import ROOT, load_config

AHORA_MIN = 10        # actividad en los últimos 10 minutos = "trabajando ahora"
MAX_HOY = 8           # cuántas cosas de hoy se muestran por agente


def cargar_estetica(ruta=None):
    return load_config(ruta or ROOT / "config" / "estetica.json")


def _hora(iso):
    return iso[11:16] if iso and len(iso) >= 16 else ""


def _texto(a, nombres):
    """Lo que hizo, dicho para Antonela."""
    accion, ref = a["accion"], a["referencia"] or ""
    if accion == "recibió un pedido" and ref.startswith("derivado a "):
        destino = ref[len("derivado a "):]
        if destino == "nadie":
            return "Recibió un pedido que no entendió y te preguntó"
        return "Recibió tu pedido y se lo pasó a " + nombres.get(destino, destino)
    if accion == "recibió un pedido":
        return "Recibió tu pedido (%s)" % ref if ref else "Recibió tu pedido"
    if accion == "pidió aprobación":
        return "Te dejó algo para aprobar"
    if accion == "la editora devolvió una pieza":
        return "La Editora devolvió un texto para mejorarlo"
    return accion[:1].upper() + accion[1:]


def estetica(cfg, almacen, crons=None, ahora=None, datos=None):
    ahora = ahora or datetime.now()
    datos = datos or cargar_estetica()
    hoy = ahora.strftime("%Y-%m-%d")
    reciente = (ahora - timedelta(minutes=AHORA_MIN)).isoformat(timespec="seconds")
    actividad = almacen.actividad(limite=2000, desde=hoy)          # la más nueva primero
    esperando = {}
    for ap in almacen.aprobaciones("esperando"):
        esperando[ap["agente"]] = esperando.get(ap["agente"], 0) + 1
    agente_de_cron = {c["id"]: c["agente"] for c in (crons or [])}
    tareas_hoy = {}
    for c in almacen.corridas(limite=200):
        if c["fecha"][:10] == hoy and c["cron_id"] in agente_de_cron and c["estado"] == "ok":
            ag = agente_de_cron[c["cron_id"]]
            tareas_hoy[ag] = tareas_hoy.get(ag, 0) + 1

    fichas = datos.get("agentes", {})
    config_agentes = cfg.get("agents", {})
    nombres = {k: v.get("nombre", k) for k, v in fichas.items()}

    def ficha(id_):
        f = fichas.get(id_, {})
        armado = id_ == "orquestador" or bool(config_agentes.get(id_, {}).get("construido"))
        suyas = [a for a in actividad if a["actor"] == id_]
        if not armado:
            estado = "no_llega"
        elif suyas and suyas[0]["fecha"] >= reciente:
            estado = "trabajando"
        elif suyas or tareas_hoy.get(id_):
            estado = "trabajo_hoy"
        else:
            estado = "tranquilo"
        return {
            "id": id_,
            "nombre": f.get("nombre", id_),
            "puesto": f.get("puesto", ""),
            "equipo": f.get("equipo", []),
            "hace": f.get("hace", ""),
            "nunca": f.get("nunca", ""),
            "estado": estado,
            "cosas_hoy": len(suyas) + tareas_hoy.get(id_, 0),
            "para_aprobar": esperando.get(id_, 0),
            "hoy": [{"hora": _hora(a["fecha"]), "texto": _texto(a, nombres)} for a in suyas[:MAX_HOY]],
            "tareas_automaticas_hoy": tareas_hoy.get(id_, 0),
        }

    salas = [{"id": s["id"], "nombre": s["nombre"], "frase": s.get("frase", ""),
              "agentes": [ficha(a) for a in s.get("agentes", [])]} for s in datos.get("salas", [])]
    todos = [a for s in salas for a in s["agentes"]]
    return {
        "salas": salas,
        "resumen": {
            "armados": sum(1 for a in todos if a["estado"] != "no_llega"),
            "total": len(todos),
            "trabajando": sum(1 for a in todos if a["estado"] == "trabajando"),
            "cosas_hoy": sum(a["cosas_hoy"] for a in todos),
        },
    }
