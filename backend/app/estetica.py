"""La estética virtual del panel ("Mi estética"): cada agente en su sala, con lo que hizo hoy.

Todo sale de datos reales: config/agents.json (quién está armado), config/estetica.json (salas y textos),
la actividad de hoy, la cola de Aprobar y las corridas de las tareas automáticas.
Solo lee. La actividad nunca tiene datos de clientas (ver storage.py).
"""
from datetime import datetime, timedelta

from .config import ROOT, load_config

AHORA_MIN = 10        # actividad en los últimos 10 minutos = "trabajando ahora"
MAX_HOY = 8           # cuántas cosas de hoy se muestran por agente
MAX_FEED = 30         # cuántas cosas de hoy se muestran en "Equipo en vivo"
MAX_ESPERA = 3        # cuántas cosas para aprobar se muestran por agente
LARGO_RESUMEN = 160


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


def _resumen(texto):
    """La primera parte de un borrador, para mostrarlo chiquito (el texto completo está en Aprobar)."""
    lineas = [x.strip() for x in (texto or "").splitlines() if x.strip()]
    if lineas and lineas[0].startswith("Para Instagram"):
        lineas = [x for x in lineas if x.startswith("Tema:")] or lineas
        lineas = [lineas[0][len("Tema:"):].strip() if lineas[0].startswith("Tema:") else lineas[0]]
    r = " ".join(lineas)
    return r if len(r) <= LARGO_RESUMEN else r[:LARGO_RESUMEN - 1].rstrip() + "…"


def _posteo(texto):
    """El texto del posteo de una pieza de Instagram (lo que se copia al aprobar)."""
    i = texto.find("TEXTO DEL POSTEO")
    if i < 0:
        return texto.strip()
    r = texto[i + len("TEXTO DEL POSTEO"):]
    for fin in ("PLACAS PARA CANVA", "TEXTO DE LAS PLACAS", "PANTALLAS DEL REEL", "GUION PARA GRABAR"):
        j = r.find(fin)
        if j >= 0:
            r = r[:j]
    return r.strip()


def estetica(cfg, almacen, crons=None, ahora=None, datos=None):
    ahora = ahora or datetime.now()
    datos = datos or cargar_estetica()
    hoy = ahora.strftime("%Y-%m-%d")
    reciente = (ahora - timedelta(minutes=AHORA_MIN)).isoformat(timespec="seconds")
    actividad = almacen.actividad(limite=2000, desde=hoy)          # la más nueva primero
    esperando, espera = {}, {}
    for ap in almacen.aprobaciones("esperando"):
        esperando[ap["agente"]] = esperando.get(ap["agente"], 0) + 1
        espera.setdefault(ap["agente"], []).append(
            {"id": ap["id"], "tipo": ap["tipo"], "resumen": _resumen(ap["borrador"]), "creado": ap["creado"],
             "posteo": _posteo(ap["borrador"]) if ap["tipo"] == "instagram" else None})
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
            "esperando": espera.get(id_, [])[:MAX_ESPERA],
            "ultima": suyas[0]["fecha"] if suyas else None,
            "hoy": [{"hora": _hora(a["fecha"]), "texto": _texto(a, nombres)} for a in suyas[:MAX_HOY]],
            "tareas_automaticas_hoy": tareas_hoy.get(id_, 0),
        }

    salas = [{"id": s["id"], "nombre": s["nombre"], "frase": s.get("frase", ""),
              "agentes": [ficha(a) for a in s.get("agentes", [])]} for s in datos.get("salas", [])]
    todos = [a for s in salas for a in s["agentes"]]
    de_equipo = {a["id"] for a in todos}
    feed = []
    for a in actividad:
        if a["actor"] not in de_equipo:
            continue
        item = {"agente": a["actor"], "nombre": nombres.get(a["actor"], a["actor"]), "fecha": a["fecha"],
                "hora": _hora(a["fecha"]), "texto": _texto(a, nombres), "pasa_a": None}
        ref = a["referencia"] or ""
        if a["accion"] == "recibió un pedido" and ref.startswith("derivado a ") and ref[len("derivado a "):] in de_equipo:
            destino = ref[len("derivado a "):]
            item["pasa_a"] = {"id": destino, "nombre": nombres.get(destino, destino)}
        feed.append(item)
        if len(feed) >= MAX_FEED:
            break
    return {
        "ahora": ahora.isoformat(timespec="seconds"),
        "feed": feed,
        "salas": salas,
        "resumen": {
            "armados": sum(1 for a in todos if a["estado"] != "no_llega"),
            "total": len(todos),
            "trabajando": sum(1 for a in todos if a["estado"] == "trabajando"),
            "esperan_ok": sum(a["para_aprobar"] for a in todos),
            "cosas_hoy": sum(a["cosas_hoy"] for a in todos),
        },
    }
