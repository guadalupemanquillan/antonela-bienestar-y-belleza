"""Pruebas de la API, el login y las claves cifradas (IT-5, IT-6).

Necesitan las dependencias de requirements.txt (correr con .venv). Si no están, se saltean.
Usan una base temporal, un secreto de prueba y una contraseña de prueba generados acá.
"""
import os
import secrets
import tempfile
import unittest
from datetime import datetime, timedelta
from pathlib import Path

try:
    from fastapi.testclient import TestClient
    from app.api import crear_app
    from app.auth import crear_token, hashear
    from app.credentials import Credenciales, CredencialError, nueva_clave
    HAY_DEPENDENCIAS = True
except ImportError:
    HAY_DEPENDENCIAS = False

from app.approvals import ColaAprobaciones
from app.config import load_config
from app.storage import ANTONELA, AlmacenLocal


@unittest.skipUnless(HAY_DEPENDENCIAS, "faltan las dependencias de la API (usar .venv)")
class TestApi(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.almacen = AlmacenLocal(Path(self.tmp.name) / "test.db")
        self.secreto = secrets.token_urlsafe(48)
        self.contrasena = secrets.token_urlsafe(16)
        self.almacen.guardar_usuario("prueba", hashear(self.contrasena))
        self.app = crear_app(load_config(), self.almacen, secreto=self.secreto, clave_cifrado=nueva_clave())
        self.c = TestClient(self.app)

    def tearDown(self):
        self.almacen.cerrar()
        self.tmp.cleanup()

    def entrar(self):
        r = self.c.post("/api/v1/auth/login", json={"usuario": "prueba", "contrasena": self.contrasena})
        self.assertEqual(r.status_code, 200)
        return {"Authorization": "Bearer " + r.json()["token"]}

    def test_sin_login_no_entra(self):
        for ruta in ("/api/v1/reporte", "/api/v1/aprobaciones", "/api/v1/clientas", "/api/v1/credenciales"):
            self.assertEqual(self.c.get(ruta).status_code, 401, ruta)

    def test_contrasena_mala(self):
        r = self.c.post("/api/v1/auth/login", json={"usuario": "prueba", "contrasena": "mala"})
        self.assertEqual(r.status_code, 401)
        self.assertNotIn("prueba", r.text)

    def test_limite_de_intentos(self):
        for _ in range(5):
            self.c.post("/api/v1/auth/login", json={"usuario": "prueba", "contrasena": "mala"})
        r = self.c.post("/api/v1/auth/login", json={"usuario": "prueba", "contrasena": self.contrasena})
        self.assertEqual(r.status_code, 429)

    def test_token_vencido_o_falso(self):
        viejo, _ = crear_token("prueba", "admin", self.secreto, segundos=-10)
        falso, _ = crear_token("prueba", "admin", "otro-secreto-" + "x" * 40)
        for t in (viejo, falso, "basura"):
            r = self.c.get("/api/v1/reporte", headers={"Authorization": "Bearer " + t})
            self.assertEqual(r.status_code, 401)

    def test_contenido_de_instagram_desde_el_panel(self):
        self.assertEqual(self.c.get("/api/v1/instagram/aprobadas").status_code, 401)
        h = self.entrar()
        r = self.c.post("/api/v1/chat", json={"texto": "Contenido de hoy para Instagram"}, headers=h)
        self.assertEqual(r.json()["agente"], "contenido")
        piezas = [x for x in self.c.get("/api/v1/aprobaciones", headers=h).json() if x["tipo"] == "instagram"]
        self.assertEqual(len(piezas), 3)   # el paquete del día: carrusel, reel de texto y video hablado
        a = piezas[0]
        self.assertIn("TEXTO DEL POSTEO", a["borrador"])
        self.assertEqual(self.c.get("/api/v1/instagram/aprobadas", headers=h).json(), [])
        corregido = a["borrador"].replace("TEXTO DEL POSTEO", "TEXTO DEL POSTEO\nCorregido por Antonela.", 1)
        self.assertEqual(self.c.post("/api/v1/aprobaciones/%d/aprobar" % a["id"], json={"texto_final": corregido},
                                     headers=h).status_code, 200)
        [lista] = self.c.get("/api/v1/instagram/aprobadas", headers=h).json()
        self.assertIn("Corregido por Antonela.", lista["texto"])
        self.assertEqual(self.almacen.novedades(), [])   # aprobar contenido no publica nada en la web

    def test_chat_y_reporte(self):
        h = self.entrar()
        r = self.c.post("/api/v1/chat", json={"texto": "¿Qué turnos tengo mañana?"}, headers=h)
        self.assertEqual(r.json()["agente"], "agenda")
        r = self.c.get("/api/v1/reporte", headers=h).json()
        self.assertEqual(r["esperando_ok"], 0)
        self.assertIn("No hay mensajes esperando tu OK", r["texto"])

    def test_aprobar_desde_el_panel(self):
        h = self.entrar()
        id_ = ColaAprobaciones(self.almacen).pedir("recepcionista", "Hola")
        lista = self.c.get("/api/v1/aprobaciones", headers=h).json()
        self.assertEqual([a["id"] for a in lista], [id_])
        r = self.c.post("/api/v1/aprobaciones/%d/aprobar" % id_, json={"texto_final": "Hola, linda"}, headers=h)
        self.assertEqual(r.status_code, 200)
        self.assertEqual(self.c.post("/api/v1/aprobaciones/%d/descartar" % id_, headers=h).status_code, 409)
        self.assertEqual(self.almacen.aprobacion(id_)["decidido_por"], ANTONELA)

    def test_turnos_y_sena_desde_el_panel(self):
        h = self.entrar()
        c = self.almacen.insertar_clienta({"nombre": "Prueba", "telefono": "2804000001"})
        s = self.almacen.insertar_servicio({"nombre": "s"}, ANTONELA)
        manana = (datetime.now() + timedelta(days=1)).strftime("%Y-%m-%d")
        t = self.almacen.crear_turno_pendiente(c, s, manana + "T11:00", "agenda")
        self.assertEqual(len(self.c.get("/api/v1/turnos?dia=" + manana, headers=h).json()), 1)
        self.assertEqual(self.c.post("/api/v1/turnos/%d/sena" % t, headers=h).status_code, 200)
        r = self.c.post("/api/v1/turnos/%d/estado" % t, json={"estado": "confirmado"}, headers=h)
        self.assertEqual(r.status_code, 200)
        self.assertEqual(self.almacen.turno(t)["estado"], "confirmado")
        r = self.c.post("/api/v1/turnos/%d/estado" % t, json={"estado": "pendiente"}, headers=h)
        self.assertEqual(r.status_code, 422)

    def test_clienta_repetida(self):
        h = self.entrar()
        d = {"nombre": "Prueba", "telefono": "280 400 0001"}
        self.assertEqual(self.c.post("/api/v1/clientas", json=d, headers=h).status_code, 200)
        self.assertEqual(self.c.post("/api/v1/clientas", json=d, headers=h).status_code, 409)

    def test_no_hay_delete(self):
        rutas = [r for r in self.app.routes if "DELETE" in getattr(r, "methods", set())]
        self.assertEqual(rutas, [])

    def test_claves_nunca_se_devuelven(self):
        h = self.entrar()
        valor = "clave-de-prueba-" + secrets.token_hex(8)
        r = self.c.put("/api/v1/credenciales/LLM_API_KEY", json={"valor": valor}, headers=h)
        self.assertEqual(r.status_code, 200)
        estado = self.c.get("/api/v1/credenciales", headers=h)
        self.assertNotIn(valor, estado.text)
        self.assertTrue(next(x for x in estado.json() if x["nombre"] == "LLM_API_KEY")["cargada"])
        self.assertNotIn(valor, str(self.almacen._varios("SELECT * FROM credenciales")))
        self.assertEqual(self.c.put("/api/v1/credenciales/CUALQUIERA", json={"valor": "x"}, headers=h).status_code, 400)

    def test_web_publica_sin_datos_de_clientas(self):
        from app.negocio import cargar_negocio
        cargar_negocio(self.almacen)
        self.almacen.insertar_clienta({"nombre": "Clienta Secreta", "telefono": "2804000009"})
        r = self.c.get("/api/v1/publico")
        self.assertEqual(r.status_code, 200)
        d = r.json()
        self.assertEqual(sorted(d), ["contacto", "horario", "hoy", "novedades", "packs", "pautas", "preguntas", "promociones", "proximos_dias", "servicios"])
        self.assertEqual({s["nombre"]: s["precio"] for s in d["servicios"]}["Masajes"], 60000)
        self.assertNotIn("Secreta", r.text)
        self.assertNotIn("2804000009", r.text)

    def test_pagina_web_y_panel(self):
        from app.negocio import cargar_negocio
        cargar_negocio(self.almacen)
        web = self.c.get("/")
        self.assertEqual(web.status_code, 200)
        self.assertIn('"@type": "BeautySalon"', web.text)
        self.assertIn("Trelew", web.text)
        self.assertNotIn("</script><", web.text.split("application/ld+json")[1].split("</script>")[0])
        self.assertEqual(self.c.get("/panel").status_code, 200)
        self.assertEqual(self.c.get("/web/web.js").status_code, 200)

    def test_errores_sin_detalles_y_cabeceras(self):
        h = self.entrar()
        r = self.c.get("/api/v1/turnos?dia=hola", headers=h)
        self.assertEqual(r.status_code, 400)
        self.assertEqual(r.headers["X-Frame-Options"], "DENY")


@unittest.skipUnless(HAY_DEPENDENCIAS, "faltan las dependencias de la API (usar .venv)")
class TestCredenciales(unittest.TestCase):
    def test_clave_equivocada_no_lee(self):
        tmp = tempfile.TemporaryDirectory()
        alm = AlmacenLocal(Path(tmp.name) / "t.db")
        try:
            Credenciales(alm, nueva_clave()).guardar("LLM_API_KEY", "abc", ANTONELA)
            with self.assertRaises(CredencialError):
                Credenciales(alm, nueva_clave()).leer("LLM_API_KEY")
            with self.assertRaises(CredencialError):
                Credenciales(alm, "")
        finally:
            alm.cerrar()
            tmp.cleanup()

    def test_solo_antonela_carga_claves(self):
        from app.storage import PermisoDenegado
        tmp = tempfile.TemporaryDirectory()
        alm = AlmacenLocal(Path(tmp.name) / "t.db")
        try:
            with self.assertRaises(PermisoDenegado):
                Credenciales(alm, nueva_clave()).guardar("LLM_API_KEY", "abc", "recepcionista")
        finally:
            alm.cerrar()
            tmp.cleanup()


if __name__ == "__main__":
    unittest.main()


@unittest.skipUnless(HAY_DEPENDENCIAS, "faltan las dependencias de la API (usar .venv)")
class TestLinkDePrueba(unittest.TestCase):
    """Render: claves que inventa el servidor, Google afuera y usuario desde variables."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.alm = AlmacenLocal(Path(self.tmp.name) / "t.db")
        self.viejas = {k: os.environ.get(k) for k in ("SITIO_PRUEBA", "PANEL_USUARIO", "PANEL_CONTRASENA")}

    def tearDown(self):
        for k, v in self.viejas.items():
            if v is None:
                os.environ.pop(k, None)
            else:
                os.environ[k] = v
        self.alm.cerrar()
        self.tmp.cleanup()

    def test_clave_larga_no_fernet_sirve(self):
        clave = secrets.token_hex(32)   # no es formato Fernet
        Credenciales(self.alm, clave).guardar("LLM_API_KEY", "abc", ANTONELA)
        self.assertEqual(Credenciales(self.alm, clave).leer("LLM_API_KEY"), "abc")
        with self.assertRaises(CredencialError):
            Credenciales(self.alm, "corta")

    def test_sitio_prueba_no_se_indexa(self):
        os.environ["SITIO_PRUEBA"] = "1"
        c = TestClient(crear_app(load_config(), self.alm, secreto=secrets.token_urlsafe(48), clave_cifrado=nueva_clave()))
        r = c.get("/robots.txt")
        self.assertIn("Disallow: /\n", r.text)
        self.assertEqual(r.headers.get("X-Robots-Tag"), "noindex, nofollow")
        os.environ["SITIO_PRUEBA"] = ""
        r = c.get("/robots.txt")
        self.assertNotIn("X-Robots-Tag", r.headers)
        self.assertIn("Allow: /\n", r.text)

    def test_usuario_desde_variables_no_pisa(self):
        from app.auth import coincide
        from app.servidor import usuario_desde_variables
        os.environ.pop("PANEL_USUARIO", None)
        self.assertFalse(usuario_desde_variables(self.alm))
        os.environ["PANEL_USUARIO"] = "anto"
        os.environ["PANEL_CONTRASENA"] = "una-clave-larga-1"
        self.assertTrue(usuario_desde_variables(self.alm))
        os.environ["PANEL_CONTRASENA"] = "otra-clave-larga-2"
        self.assertFalse(usuario_desde_variables(self.alm))
        self.assertTrue(coincide("una-clave-larga-1", self.alm.usuario("anto")["contrasena_hash"]))

    def test_contrasena_corta_no_tira_la_web(self):
        from app.servidor import usuario_desde_variables
        os.environ["PANEL_USUARIO"] = "corta"
        os.environ["PANEL_CONTRASENA"] = "corta"
        try:
            self.assertFalse(usuario_desde_variables(self.alm))
            self.assertIsNone(self.alm.usuario("corta"))
        finally:
            os.environ.pop("PANEL_USUARIO", None)
            os.environ.pop("PANEL_CONTRASENA", None)
