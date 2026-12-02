"""Pruebas de las placas del carrusel como imágenes (UJ-17): tamaño, marca, fuentes dentro del repo,
texto que nunca se corta (avisa), margen del 10%, control de calidad, y la descarga desde el panel solo con login."""
import io
import os
import tempfile
import unittest
from datetime import datetime
from pathlib import Path

from PIL import Image

from app.agents.contenido import leer_banco
from app.placas import FUENTES, Placas, PlacasError, cargar_marca, elegir_acento, spec_carrusel
from app.skills import cargar

CIERRE = "Coordiná tu evaluación | Escribinos por mensaje directo · @bienestarybellezaa"


def carruseles():
    return [p for p in leer_banco(cargar("contenido", "banco-de-piezas").cuerpo) if p["formato"] == "carrusel"]


class TestMotor(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.motor = Placas()
        cls.pieza = next(p for p in carruseles() if p.get("foto"))
        cls.spec = spec_carrusel(cls.pieza["placas"], CIERRE, cls.pieza["foto"])

    def test_las_fuentes_estan_en_el_repo_con_su_licencia(self):
        m = cargar_marca()
        for f in m["fuentes"].values():
            self.assertTrue((FUENTES / f["archivo"]).is_file(), f["archivo"])
        for nombre in ("OFL-CormorantGaramond.txt", "OFL-Montserrat.txt", "OFL-GreatVibes.txt"):
            self.assertIn("SIL Open Font License", (FUENTES / nombre).read_text(encoding="utf-8"))

    def test_png_de_1080_por_1350_con_su_marca(self):
        png = self.motor.dibujar(self.spec, 2)
        self.assertTrue(png.startswith(b"\x89PNG"))
        img = Image.open(io.BytesIO(png)).convert("RGB")
        self.assertEqual(img.size, (1080, 1350))
        colores = {c for _, c in img.getcolors(1080 * 1350)}
        def cerca(hexa, tol=40):
            r, g, b = (int(hexa[i:i + 2], 16) for i in (1, 3, 5))
            return any(abs(r - x) + abs(g - y) + abs(b - z) <= tol for x, y, z in colores)
        self.assertTrue(cerca("#6E2A3A"), "títulos en bordó")
        self.assertTrue(cerca("#E07A9B"), "palabra destacada en rosa")
        self.assertTrue(cerca("#FBE4EA"), "fondo rosa suave")
        cierre = Image.open(io.BytesIO(self.motor.dibujar(self.spec, len(self.spec)))).convert("RGB")
        r, g, b = cierre.getpixel((540, 675))
        self.assertLess(r + g + b, 400)   # la de cierre, en bordó

    def test_todo_el_banco_entra_sin_avisos(self):
        for p in carruseles():
            spec = spec_carrusel(p["placas"], CIERRE, p.get("foto"), p["pilar"])
            self.assertEqual(self.motor.revisar(spec), [], p["tema"])

    def test_nada_fuera_del_margen_del_10_por_ciento(self):
        mx, my = 108, 135
        for p in self.spec:
            lineas, avisos, tarjeta = self.motor.ubicar(p)
            self.assertEqual(avisos, [])
            x0, y0, x1, y1 = tarjeta
            self.assertTrue(x0 >= mx and y0 >= my and x1 <= 1080 - mx and y1 <= 1350 - my, p["titulo"])
            for _, renglon, x, y, f in lineas:
                self.assertGreaterEqual(x, mx)
                self.assertLessEqual(x + f.getlength(renglon), 1080 - mx)
            for zona in self.motor.cajas(p).values():
                self.assertTrue(zona[0] >= mx and zona[1] >= my and zona[2] <= 1080 - mx and zona[3] <= 1350 - my)

    def test_si_no_entra_achica_avisa_y_nunca_corta(self):
        largo = " ".join(["Una idea larguísima que no termina nunca"] * 14)
        placa = {"tipo": "contenido", "titulo": "Mucho texto", "texto": largo, "acento": "texto"}
        lineas, avisos, _ = self.motor.ubicar(placa)
        self.assertEqual(len(avisos), 1)
        self.assertIn("no entra", avisos[0])
        texto = " ".join(r for rol, r, *_ in lineas if rol == "texto")
        self.assertEqual(texto, largo)   # todo el texto, sin cortar
        tam = min(f.size for rol, _, _, _, f in lineas if rol == "titulo")
        self.assertEqual(tam, cargar_marca()["tamanos"]["titulo"][1])   # llegó al mínimo de la marca

    def test_control_de_calidad(self):
        mala = [{"tipo": "portada", "titulo": "Una portada que es demasiado larga para leer bien", "texto": "", "acento": "nada"}]
        avisos = " | ".join(self.motor.revisar(mala))
        for parte in ("entre 5 y 10", "cierre", "7 palabras", "destacada"):
            self.assertIn(parte, avisos)

    def test_palabra_destacada_dentro_del_titulo(self):
        self.assertEqual(elegir_acento("Resultados progresivos"), "progresivos")
        self.assertEqual(elegir_acento("Qué es"), "Qué")
        self.assertEqual(elegir_acento("Fácil de regalar", "regalar"), "regalar")
        for p in self.spec:
            self.assertIn(p["acento"], p["titulo"].split())

    def test_fotos_solo_reales(self):
        self.assertIsNone(self.motor.ruta_foto("../.env"))
        self.assertIsNone(self.motor.ruta_foto("no-existe"))
        self.assertIsNotNone(self.motor.ruta_foto("maquina-laser"))
        self.assertNotIn("foto", spec_carrusel(self.pieza["placas"], CIERRE, "../../secreto")[0])
        with self.assertRaises(PlacasError):
            self.motor.dibujar(self.spec, 99)


class TestDescargaDesdeElPanel(unittest.TestCase):
    def setUp(self):
        from fastapi.testclient import TestClient
        from app.api import crear_app
        from app.auth import hashear
        from app.config import load_config
        from app.negocio import cargar_negocio
        from app.storage import AlmacenLocal
        self.tmp = tempfile.TemporaryDirectory()
        self.almacen = AlmacenLocal(Path(self.tmp.name) / "t.db")
        cargar_negocio(self.almacen)
        self.almacen.guardar_usuario("antonela", hashear("una-clave-larga-123"))
        from app.credentials import nueva_clave
        self.c = TestClient(crear_app(load_config(), self.almacen, secreto="x" * 40, clave_cifrado=nueva_clave()))
        t = self.c.post("/api/v1/auth/login", json={"usuario": "antonela", "contrasena": "una-clave-larga-123"}).json()["token"]
        self.h = {"Authorization": "Bearer " + t}

    def tearDown(self):
        self.almacen.cerrar()
        self.tmp.cleanup()

    def test_ver_y_descargar_las_placas_con_login(self):
        self.c.post("/api/v1/chat", json={"texto": "Contenido de hoy para Instagram"}, headers=self.h)
        aprob = [a for a in self.c.get("/api/v1/aprobaciones", headers=self.h).json() if a["tipo"] == "instagram"]
        self.assertEqual(len(aprob), 3)
        vistas = {a["id"]: self.c.get("/api/v1/contenido/%d" % a["id"], headers=self.h).json() for a in aprob}
        [(id_carrusel, carrusel)] = [(i, v) for i, v in vistas.items() if v["formato"] == "carrusel"]
        self.assertGreaterEqual(len(carrusel["placas"]), 5)
        [video] = [v for v in vistas.values() if v["formato"] == "video_hablado"]
        self.assertEqual(video["placas"], [])
        self.assertTrue(video["foto"].startswith("/web/fotos/"))
        self.assertEqual(self.c.get(video["foto"]).status_code, 200)   # la foto es la de la web (pública)
        r = self.c.get("/api/v1/contenido/%d/placas/1" % id_carrusel, headers=self.h)
        self.assertEqual(r.status_code, 200)
        self.assertEqual(r.headers["content-type"], "image/png")
        self.assertIn("placa-1.png", r.headers["content-disposition"])
        self.assertEqual(Image.open(io.BytesIO(r.content)).size, (1080, 1350))
        self.assertIn("blob:", r.headers["content-security-policy"])   # el panel las muestra desde la memoria
        # sin login, nada
        self.assertEqual(self.c.get("/api/v1/contenido/%d" % id_carrusel).status_code, 401)
        self.assertEqual(self.c.get("/api/v1/contenido/%d/placas/1" % id_carrusel).status_code, 401)
        # placas o publicaciones que no existen
        self.assertEqual(self.c.get("/api/v1/contenido/%d/placas/99" % id_carrusel, headers=self.h).status_code, 404)
        self.assertEqual(self.c.get("/api/v1/contenido/9999", headers=self.h).status_code, 404)

    def test_un_mensaje_para_una_clienta_no_se_ve_como_contenido(self):
        from app.approvals import ColaAprobaciones
        id_ = ColaAprobaciones(self.almacen).pedir("recepcionista", "Hola, te confirmo el turno")
        self.assertEqual(self.c.get("/api/v1/contenido/%d" % id_, headers=self.h).status_code, 404)


if __name__ == "__main__":
    unittest.main()
