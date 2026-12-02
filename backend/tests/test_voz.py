"""Pruebas del micrófono del chat con ElevenLabs SIMULADO (Regla 9).

No se conecta a ElevenLabs de verdad. Cubre: sin login, sin llave, con llave (el texto vuelve y la llave
sale de Más → Claves), audio muy largo o muy corto, tipo no válido, proveedor caído (sin detalles),
tope por hora, que el audio no se guarde y que el pedido a ElevenLabs se arme como dice su documentación.
"""
import json
import secrets
import tempfile
import unittest
from pathlib import Path
from unittest import mock

try:
    import httpx
    from fastapi.testclient import TestClient
    from app.api import crear_app
    from app.auth import hashear
    from app.credentials import nueva_clave
    from app import voz as modulo_voz
    HAY_DEPENDENCIAS = True
except ImportError:
    HAY_DEPENDENCIAS = False

from app.config import load_config
from app.storage import AlmacenLocal

AUDIO = b"\x1aE\xdf\xa3" + b"\x00" * 4000  # parece un webm; el simulado no lo escucha


class VozSimulada:
    """Hace de ElevenLabs: guarda lo que recibió y devuelve un texto fijo."""
    pedidos = []
    respuesta = "  contenido   de hoy  "
    falla = False

    def __init__(self, llave, cfg):
        self.llave, self.cfg = llave, cfg

    def transcribir(self, audio, tipo, idioma):
        VozSimulada.pedidos.append({"llave": self.llave, "bytes": len(audio), "tipo": tipo, "idioma": idioma})
        if VozSimulada.falla:
            raise modulo_voz.VozError("respuesta 500 con datos internos")
        return VozSimulada.respuesta


def cfg_voz(**cambios):
    cfg = modulo_voz.cargar_voz()
    cfg.update(cambios)
    return cfg


@unittest.skipUnless(HAY_DEPENDENCIAS, "faltan las dependencias de la API (usar .venv)")
class TestVozAPI(unittest.TestCase):
    def setUp(self, **cambios):
        VozSimulada.pedidos, VozSimulada.respuesta, VozSimulada.falla = [], "  contenido   de hoy  ", False
        self.tmp = tempfile.TemporaryDirectory()
        self.almacen = AlmacenLocal(Path(self.tmp.name) / "test.db")
        self.contrasena = secrets.token_urlsafe(16)
        self.almacen.guardar_usuario("prueba", hashear(self.contrasena))
        self.armar()
        self.llave = "sk_prueba_" + secrets.token_hex(8)

    def armar(self, **cambios):
        app = crear_app(load_config(), self.almacen, secreto=secrets.token_urlsafe(48), clave_cifrado=nueva_clave(),
                        cfg_voz=cfg_voz(**cambios), proveedores_voz={"elevenlabs": VozSimulada})
        self.c = TestClient(app)
        r = self.c.post("/api/v1/auth/login", json={"usuario": "prueba", "contrasena": self.contrasena})
        self.h = {"Authorization": "Bearer " + r.json()["token"]}

    def tearDown(self):
        self.almacen.cerrar()
        self.tmp.cleanup()

    def conectar(self):
        r = self.c.put("/api/v1/credenciales/VOZ_API_KEY", json={"valor": self.llave}, headers=self.h)
        self.assertEqual(r.status_code, 200, r.text)

    def hablar(self, audio=AUDIO, tipo="audio/webm;codecs=opus", con_login=True):
        h = dict(self.h) if con_login else {}
        h["Content-Type"] = tipo
        return self.c.post("/api/v1/voz/texto", content=audio, headers=h)

    def test_sin_login_no_anda(self):
        self.assertEqual(self.c.get("/api/v1/voz").status_code, 401)
        self.assertEqual(self.hablar(con_login=False).status_code, 401)
        self.assertEqual(VozSimulada.pedidos, [])

    def test_sin_llave_avisa_que_falta_conectar(self):
        self.assertFalse(self.c.get("/api/v1/voz", headers=self.h).json()["conectada"])
        r = self.hablar()
        self.assertEqual(r.status_code, 409)
        self.assertIn("Más → Claves", r.json()["message"])
        self.assertEqual(VozSimulada.pedidos, [])

    def test_con_llave_devuelve_el_texto(self):
        self.conectar()
        estado = self.c.get("/api/v1/voz", headers=self.h).json()
        self.assertTrue(estado["conectada"])
        self.assertEqual(estado["max_segundos"], 60)
        r = self.hablar()
        self.assertEqual(r.status_code, 200, r.text)
        self.assertEqual(r.json(), {"texto": "contenido de hoy"})
        p = VozSimulada.pedidos[0]
        self.assertEqual(p["llave"], self.llave)  # la llave sale de Claves, no del código
        self.assertEqual(p["tipo"], "audio/webm")
        self.assertEqual(p["idioma"], "es")
        self.assertEqual(p["bytes"], len(AUDIO))

    def test_el_texto_va_al_chat_como_si_lo_hubiera_escrito(self):
        self.conectar()
        texto = self.hablar().json()["texto"]
        r = self.c.post("/api/v1/chat", json={"texto": texto}, headers=self.h)
        self.assertEqual(r.status_code, 200)
        self.assertTrue(r.json()["respuesta"])

    def test_iphone_manda_mp4(self):
        self.conectar()
        self.assertEqual(self.hablar(tipo="audio/mp4").status_code, 200)
        self.assertEqual(VozSimulada.pedidos[0]["tipo"], "audio/mp4")

    def test_audio_muy_largo(self):
        self.conectar()
        r = self.hablar(audio=b"\x00" * 2000001)
        self.assertEqual(r.status_code, 413)
        self.assertEqual(VozSimulada.pedidos, [])

    def test_audio_muy_corto_o_tipo_raro(self):
        self.conectar()
        self.assertEqual(self.hablar(audio=b"\x00" * 10).status_code, 400)
        self.assertEqual(self.hablar(tipo="text/html").status_code, 400)
        self.assertEqual(self.hablar(tipo="application/json").status_code, 400)
        self.assertEqual(VozSimulada.pedidos, [])

    def test_proveedor_caido_no_muestra_detalles(self):
        self.conectar()
        VozSimulada.falla = True
        r = self.hablar()
        self.assertEqual(r.status_code, 502)
        self.assertNotIn("internos", r.text)
        self.assertNotIn(self.llave, r.text)

    def test_si_no_se_entiende_nada(self):
        self.conectar()
        VozSimulada.respuesta = "   "
        self.assertEqual(self.hablar().status_code, 422)

    def test_tope_por_hora(self):
        self.armar(por_hora=2)
        self.conectar()
        self.assertEqual(self.hablar().status_code, 200)
        self.assertEqual(self.hablar().status_code, 200)
        self.assertEqual(self.hablar().status_code, 429)
        self.assertEqual(len(VozSimulada.pedidos), 2)

    def test_proveedor_desconocido_en_la_config(self):
        self.armar(proveedor="otro")
        self.conectar()
        self.assertFalse(self.c.get("/api/v1/voz", headers=self.h).json()["conectada"])
        self.assertEqual(self.hablar().status_code, 409)

    def test_el_audio_no_se_guarda(self):
        self.conectar()
        self.hablar()
        db = (Path(self.tmp.name) / "test.db").read_bytes()
        self.assertNotIn(AUDIO[:4] + b"\x00" * 64, db)
        self.assertEqual([p.name for p in Path(self.tmp.name).iterdir() if not p.name.startswith("test.db")], [])

    def test_la_llave_nunca_se_devuelve(self):
        self.conectar()
        r = self.c.get("/api/v1/credenciales", headers=self.h)
        self.assertNotIn(self.llave, r.text)
        self.assertIn("VOZ_API_KEY", r.text)


@unittest.skipUnless(HAY_DEPENDENCIAS, "faltan las dependencias de la API (usar .venv)")
class TestElevenLabs(unittest.TestCase):
    """El pedido a ElevenLabs se arma según su documentación (POST /v1/speech-to-text, multipart)."""

    def setUp(self):
        self.cfg = modulo_voz.cargar_voz()["proveedores"]["elevenlabs"]

    def test_arma_el_pedido(self):
        respuesta = httpx.Response(200, json={"language_code": "spa", "text": "el jueves no atiendo"})
        with mock.patch.object(modulo_voz.httpx, "post", return_value=respuesta) as post:
            texto = modulo_voz.ElevenLabs("sk_x", self.cfg).transcribir(AUDIO, "audio/webm", "es")
        self.assertEqual(texto, "el jueves no atiendo")
        args, kw = post.call_args
        self.assertEqual(args[0], "https://api.elevenlabs.io/v1/speech-to-text")
        self.assertEqual(kw["headers"], {"xi-api-key": "sk_x"})
        self.assertEqual(kw["data"]["model_id"], "scribe_v3")
        self.assertEqual(kw["data"]["language_code"], "es")
        self.assertEqual(kw["files"]["file"][1], AUDIO)
        self.assertEqual(kw["files"]["file"][2], "audio/webm")

    def test_errores_sin_detalles(self):
        with mock.patch.object(modulo_voz.httpx, "post", return_value=httpx.Response(401, json={"detail": "bad key"})):
            with self.assertRaises(modulo_voz.VozError) as e:
                modulo_voz.ElevenLabs("sk_x", self.cfg).transcribir(AUDIO, "audio/webm", "es")
        self.assertNotIn("bad key", str(e.exception))
        with mock.patch.object(modulo_voz.httpx, "post", side_effect=httpx.ConnectError("x")):
            with self.assertRaises(modulo_voz.VozError):
                modulo_voz.ElevenLabs("sk_x", self.cfg).transcribir(AUDIO, "audio/webm", "es")

    def test_config_sin_llave_en_el_codigo(self):
        cfg = modulo_voz.cargar_voz()
        texto = json.dumps(cfg)
        self.assertNotIn("sk_", texto)
        self.assertEqual(cfg["llave"], "VOZ_API_KEY")


if __name__ == "__main__":
    unittest.main()
