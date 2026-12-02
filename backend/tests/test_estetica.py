"""Pruebas de "Mi estética" (la estética virtual del panel): salas, estado de cada agente y lo que hizo hoy."""
import tempfile
import unittest
from datetime import datetime, timedelta
from pathlib import Path

from app.config import load_config
from app.crons import AgendaAutomatica, cargar_crons, tareas_del_sistema
from app.estetica import cargar_estetica, estetica
from app.llm import LLM
from app.negocio import cargar_negocio
from app.orchestrator import Orquestador
from app.storage import AlmacenLocal


class TestEstetica(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.almacen = AlmacenLocal(Path(self.tmp.name) / "test.db")
        cargar_negocio(self.almacen)
        self.cfg = load_config()
        self.orq = Orquestador(self.cfg, LLM({"provider": "mock"}), self.almacen)

    def tearDown(self):
        self.almacen.cerrar()
        self.tmp.cleanup()

    def agentes(self, ahora=None):
        d = estetica(self.cfg, self.almacen, cargar_crons(), ahora=ahora)
        return d, {a["id"]: a for s in d["salas"] for a in s["agentes"]}

    def test_todos_los_agentes_estan_en_una_sala_con_sus_textos(self):
        datos = cargar_estetica()
        en_salas = [a for s in datos["salas"] for a in s["agentes"]]
        self.assertEqual(len(en_salas), len(set(en_salas)))
        self.assertEqual(set(en_salas), set(self.cfg["agents"]) | {"orquestador"})
        for id_ in en_salas:
            f = datos["agentes"][id_]
            self.assertTrue(f["nombre"] and f["hace"] and f["nunca"], id_)

    def test_los_que_faltan_armar_todavia_no_llegan(self):
        d, a = self.agentes()
        self.assertEqual(a["recepcionista"]["estado"], "no_llega")
        self.assertEqual(a["contenido"]["estado"], "tranquilo")
        self.assertEqual(a["orquestador"]["estado"], "tranquilo")
        armados = sum(1 for x in self.cfg["agents"].values() if x.get("construido")) + 1
        self.assertEqual(d["resumen"]["armados"], armados)
        self.assertEqual(a["contenido"]["equipo"], ["Radar", "Guionista", "Editora", "Diseñadora"])

    def test_trabajando_ahora_y_lo_que_hizo_hoy(self):
        self.orq.atender("Contenido de hoy para Instagram")
        d, a = self.agentes()
        self.assertEqual(a["contenido"]["estado"], "trabajando")
        self.assertEqual(a["contenido"]["para_aprobar"], 3)   # el paquete del día
        self.assertIn("Te dejó algo para aprobar", [h["texto"] for h in a["contenido"]["hoy"]])
        self.assertIn("Recibió tu pedido y se lo pasó a Equipo de contenido",
                      [h["texto"] for h in a["orquestador"]["hoy"]])
        self.assertGreaterEqual(d["resumen"]["trabajando"], 2)
        # una hora después ya no está "trabajando", pero sí "hizo cosas hoy"
        _, a = self.agentes(datetime.now() + timedelta(hours=1))
        self.assertEqual(a["contenido"]["estado"], "trabajo_hoy")
        self.assertGreaterEqual(a["contenido"]["cosas_hoy"], 1)

    def test_equipo_en_vivo_feed_traspaso_y_lo_que_espera(self):
        self.orq.atender("Contenido de hoy para Instagram")
        d, a = self.agentes()
        self.assertTrue(d["ahora"])
        traspasos = [x for x in d["feed"] if x["pasa_a"]]
        self.assertEqual(traspasos[0]["agente"], "orquestador")
        self.assertEqual(traspasos[0]["pasa_a"], {"id": "contenido", "nombre": "Equipo de contenido"})
        self.assertEqual(d["feed"][0]["agente"], "contenido")     # lo más nuevo arriba
        esperando = a["contenido"]["esperando"]
        self.assertEqual(len(esperando), 3)
        esp = esperando[0]
        self.assertEqual(esp["tipo"], "instagram")
        self.assertNotIn("TEXTO DEL POSTEO", esp["resumen"])      # resumen corto: el tema
        self.assertLessEqual(len(esp["resumen"]), 160)
        self.assertIn("Pellegrini 593", esp["posteo"])            # lo que se copia al aprobar
        for e in esperando:
            for titulo in ("TEXTO DE LAS PLACAS", "PANTALLAS DEL REEL", "GUION PARA GRABAR"):
                self.assertNotIn(titulo, e["posteo"])
        self.assertEqual(d["resumen"]["esperan_ok"], 3)
        self.assertEqual(a["orquestador"]["esperando"], [])

    def test_el_feed_no_muestra_a_antonela_ni_al_sistema(self):
        self.almacen.registrar_actividad("antonela", "aprobó", "aprobación #1")
        d, _ = self.agentes()
        self.assertFalse([x for x in d["feed"] if x["agente"] in ("antonela", "sistema")])

    def test_cuenta_la_tarea_automatica_de_hoy(self):
        agenda = AgendaAutomatica(cargar_crons(), self.almacen, tareas_del_sistema(self.orq))
        agenda.correr("jefe_web_semanal", a_mano=True)
        _, a = self.agentes()
        self.assertEqual(a["jefe_web"]["tareas_automaticas_hoy"], 1)
        self.assertEqual(a["jefe_web"]["estado"], "trabajo_hoy")

    def test_no_muestra_datos_de_clientas(self):
        id_ = self.almacen.insertar_clienta({"nombre": "Clienta Secreta", "telefono": "2804111222"})
        self.almacen.registrar_actividad("antonela", "cargó una clienta", "clienta #%d" % id_)
        self.orq.atender("Contenido de hoy para Instagram")
        d, _ = self.agentes()
        self.assertNotIn("Clienta Secreta", str(d))
        self.assertNotIn("2804111222", str(d))


try:
    from fastapi.testclient import TestClient
    from app.api import crear_app
    from app.auth import hashear
    from app.credentials import nueva_clave
    HAY_API = True
except ImportError:
    HAY_API = False


@unittest.skipUnless(HAY_API, "faltan las dependencias de la API (usar .venv)")
class TestEsteticaApi(unittest.TestCase):
    def test_pide_login_y_devuelve_las_salas(self):
        import secrets
        with tempfile.TemporaryDirectory() as tmp:
            almacen = AlmacenLocal(Path(tmp) / "t.db")
            try:
                clave = secrets.token_urlsafe(16)
                almacen.guardar_usuario("prueba", hashear(clave))
                c = TestClient(crear_app(load_config(), almacen, secreto=secrets.token_urlsafe(48),
                                         clave_cifrado=nueva_clave()))
                self.assertEqual(c.get("/api/v1/estetica").status_code, 401)
                tok = c.post("/api/v1/auth/login", json={"usuario": "prueba", "contrasena": clave}).json()["token"]
                d = c.get("/api/v1/estetica", headers={"Authorization": "Bearer " + tok}).json()
                self.assertEqual([s["nombre"] for s in d["salas"]][0], "Recepción")
                self.assertIn("resumen", d)
            finally:
                almacen.cerrar()


if __name__ == "__main__":
    unittest.main()
