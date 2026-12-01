"""Pruebas de las fotos y el video reales de Antonela: en la web y sugeridos en el contenido de Instagram."""
import re
import tempfile
import unittest
from datetime import datetime
from pathlib import Path

from app.agents.contenido import Contenido
from app.approvals import ColaAprobaciones
from app.config import ROOT, load_config
from app.llm import LLM
from app.storage import AlmacenLocal

WEB = ROOT / "frontend" / "web"


class TestArchivosDeLaWeb(unittest.TestCase):
    def test_lo_que_usa_la_pagina_existe(self):
        html = (WEB / "index.html").read_text(encoding="utf-8")
        rutas = set(re.findall(r'src="/web/((?:fotos|video)/[^"]+)"', html))
        self.assertGreaterEqual(len(rutas), 5)
        for r in rutas:
            self.assertTrue((WEB / r).exists(), r)

    def test_fotos_livianas_y_sin_datos_ocultos(self):
        fotos = list((WEB / "fotos").glob("*.jpg"))
        self.assertEqual(len(fotos), 7)
        for f in fotos:
            datos = f.read_bytes()
            self.assertLess(len(datos), 300_000, f.name)
            self.assertNotIn(b"Exif", datos[:4096], f.name)   # sin ubicación ni datos del celular

    def test_el_video_no_tiene_sonido(self):
        datos = (WEB / "video" / "recorrido-del-local.mp4").read_bytes()
        self.assertLess(len(datos), 3_000_000)
        self.assertNotIn(b"soun", datos)

    def test_madera_y_laser_van_en_nuestros_equipos(self):
        html = (WEB / "index.html").read_text(encoding="utf-8")
        js = (WEB / "web.js").read_text(encoding="utf-8")
        for f in ("herramientas-de-madera.jpg", "maquina-laser.jpg"):
            self.assertNotIn("/web/fotos/" + f, html, f)     # ya no están en "Conocé el local"
            self.assertIn("/web/fotos/" + f, js, f)          # están en "Nuestros equipos"
            self.assertTrue((WEB / "fotos" / f).exists(), f)

    def test_la_portada_respeta_reducir_movimiento(self):
        css = (WEB / "web.css").read_text(encoding="utf-8")
        self.assertIn("prefers-reduced-motion: reduce) { .portada-video { display: none; }", css)
        html = (WEB / "index.html").read_text(encoding="utf-8")
        self.assertRegex(html, r"<video[^>]*\bmuted\b[^>]*\bplaysinline\b")


class TestFotoEnElContenido(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.almacen = AlmacenLocal(Path(self.tmp.name) / "t.db")
        self.equipo = Contenido(load_config(), LLM({"provider": "mock"}), self.almacen)

    def tearDown(self):
        self.almacen.cerrar()
        self.tmp.cleanup()

    def borrador(self, pedido):
        self.equipo.preparar(pedido, datetime(2026, 12, 2, 9, 0))
        return ColaAprobaciones(self.almacen).esperando()[-1]["borrador"]

    def test_la_gift_card_sugiere_su_foto(self):
        b = self.borrador("un carrusel de la gift card")
        self.assertIn("la foto de la gift card con el moño", b)
        self.assertIn("Conocé el local", b)   # la guía dice dónde encontrar la foto
        self.assertNotIn("Si tenés una foto tuya", b)

    def test_sin_foto_queda_la_guia_general(self):
        b = self.borrador("un carrusel sobre zonas")
        self.assertIn("Si tenés una foto tuya", b)
        self.assertNotIn("{foto}", b)

    def test_maderoterapia_con_su_foto(self):
        b = self.borrador("un carrusel de maderoterapia")
        self.assertIn("Maderoterapia", b)
        self.assertIn("herramientas de maderoterapia", b)
        html = (WEB / "index.html").read_text(encoding="utf-8")
        self.assertIn("<h3>Maderoterapia</h3>", html)

    def test_depilacion_laser_sin_prometer(self):
        b = self.borrador("un carrusel de depilacion laser")
        self.assertIn("Depilación láser", b)
        self.assertIn("la foto del equipo de depilación láser", b)
        self.assertNotIn("definitiva", b.lower())
        html = (WEB / "index.html").read_text(encoding="utf-8")
        self.assertIn("<h3>Depilación láser</h3>", html)
        self.assertNotIn("definitiva", html.lower())

    def test_cada_foto_del_banco_existe(self):
        for p in self.equipo.banco:
            if p.get("foto"):
                self.assertIn(p["foto"], self.equipo.fotos, p["tema"])
                self.assertTrue((WEB / "fotos" / (p["foto"] + ".jpg")).exists(), p["tema"])


if __name__ == "__main__":
    unittest.main()
