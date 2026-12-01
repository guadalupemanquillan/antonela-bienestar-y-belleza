"""Pruebas del pie legal de la web: privacidad, turnos y cancelaciones (con las pautas reales) y botón de arrepentimiento."""
import tempfile
import unittest
from pathlib import Path

from app.api import datos_publicos
from app.config import ROOT
from app.negocio import cargar_negocio
from app.storage import AlmacenLocal

WEB = ROOT / "frontend" / "web"


class TestPieLegal(unittest.TestCase):
    def setUp(self):
        self.html = (WEB / "index.html").read_text(encoding="utf-8")

    def test_las_tres_ventanitas_y_la_nota(self):
        for id_ in ("v-privacidad", "v-turnos", "v-arrepentimiento"):
            self.assertIn('<dialog class="ventana" id="%s"' % id_, self.html)
            self.assertIn('data-ventana="%s"' % id_, self.html)
        self.assertIn("Todo tratamiento requiere evaluación profesional presencial.", self.html)
        self.assertIn("Ley N° 25.326", self.html)
        self.assertIn("10 días corridos", self.html)

    def test_no_inventa_datos_ni_personas(self):
        bajo = self.html.lower()
        for inventado in ("24 hs", "24 horas", "camila", "valeria", "sofía", "matrícula", "definitiva", "unsplash"):
            self.assertNotIn(inventado, bajo, inventado)

    def test_los_turnos_salen_de_las_pautas_reales(self):
        js = (WEB / "web.js").read_text(encoding="utf-8")
        self.assertIn('$("legal-pautas")', js)
        self.assertIn("datos.pautas[tema]", js)


class TestContactoPublico(unittest.TestCase):
    def test_trae_habilitacion_y_mail_pero_nunca_un_telefono_personal(self):
        with tempfile.TemporaryDirectory() as tmp:
            almacen = AlmacenLocal(Path(tmp) / "t.db")
            try:
                cargar_negocio(almacen)
                c = datos_publicos(almacen)["contacto"]
            finally:
                almacen.cerrar()
        self.assertIn("habilitacion", c)
        self.assertIn("email_datos", c)
        self.assertEqual(set(c), {"marca", "direccion", "ciudad", "instagram", "whatsapp", "dominio", "google_maps",
                                  "habilitacion", "email_datos"})


if __name__ == "__main__":
    unittest.main()
