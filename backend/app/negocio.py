"""Carga en la base lo que ya sabemos del negocio de Antonela (IT-13).

Lee config/negocio.json (datos reales del workbook y supuestos marcados).
Se carga en nombre de Antonela porque son sus precios y sus pautas.
Nunca pisa lo que ya está cargado: si ella cambió algo desde el panel, queda lo de ella.
"""
import json
from pathlib import Path

from .config import ROOT
from .storage import ANTONELA


def cargar_negocio(almacen, ruta=None):
    ruta = Path(ruta) if ruta else ROOT / "config" / "negocio.json"
    with open(ruta, encoding="utf-8") as f:
        datos = json.load(f)
    hecho = {"servicios": 0, "packs": 0, "horario": 0, "pautas": 0}

    packs = datos.get("packs", {})
    for s in datos.get("servicios", []):
        if almacen.servicio_por_nombre(s["nombre"]):
            continue
        sid = almacen.insertar_servicio(s, ANTONELA)
        hecho["servicios"] += 1
        for n in packs.get("sesiones", []):
            almacen.insertar_pack(sid, n, packs["descuento_pct"], ANTONELA)
            hecho["packs"] += 1

    ya = {h["dia_semana"] for h in almacen.horario()}
    for h in datos.get("horario", []):
        if h["dia_semana"] not in ya:
            almacen.guardar_horario(h["dia_semana"], h["desde"], h["hasta"], ANTONELA)
            hecho["horario"] += 1

    ya = almacen.pautas()
    for tema, texto in datos.get("pautas", {}).items():
        if tema not in ya:
            almacen.guardar_pauta(tema, texto, ANTONELA)
            hecho["pautas"] += 1

    if any(hecho.values()):
        almacen.registrar_actividad("sistema", "cargó los datos del negocio",
                                    ", ".join("%s: %d" % kv for kv in hecho.items()))
    return hecho
