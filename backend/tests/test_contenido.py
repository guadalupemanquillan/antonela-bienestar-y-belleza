"""Pruebas del equipo de contenido para Instagram (UJ-7): Radar, Guionista, Editora y Diseñadora,
la cola de Aprobar (tipo "instagram", no publica nada), la tarea automática diaria y la base vieja. Base temporal."""
import json
import re
import sqlite3
import tempfile
import unittest
from datetime import datetime, timedelta
from pathlib import Path

from app.agents.contenido import Contenido, leer_banco
from app.approvals import ColaAprobaciones
from app.config import load_config
from app.crons import AgendaAutomatica, cargar_crons, tareas_del_sistema
from app.llm import LLM, LLMError
from app.negocio import cargar_negocio
from app.orchestrator import Orquestador
from app.skills import cargar
from app.storage import ANTONELA, AlmacenLocal

MARTES = datetime(2026, 12, 1, 9, 0)   # martes 1/12/2026: toca reel


class IAFalsa:
    """Un modelo de mentira que devuelve, en orden, las respuestas que le damos."""
    activo = True

    def __init__(self, respuestas):
        self.respuestas, self.llamadas = list(respuestas), []

    def complete(self, system, user, fallback=""):
        self.llamadas.append(user)
        r = self.respuestas.pop(0) if self.respuestas else ""
        if isinstance(r, Exception):
            raise r
        return r


REEL_BUENO = json.dumps({
    "posteo": "El drenaje linfático manual acompaña la movilización de líquidos. Lo sumamos según tu evaluación "
              "y suele complementar protocolos como la ultracavitación. En el local lo vemos con vos, sin recetas iguales.",
    "guion": " ".join(["Mucha gente cree que el drenaje es un masaje relajante más, y en el local lo usamos con otro "
                       "objetivo, porque acompaña la movilización de líquidos y se suma según la evaluación."] * 4)})


class Base(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.almacen = AlmacenLocal(Path(self.tmp.name) / "test.db")
        cargar_negocio(self.almacen)
        self.cfg = load_config()
        self.cola = ColaAprobaciones(self.almacen)

    def tearDown(self):
        self.almacen.cerrar()
        self.tmp.cleanup()

    def equipo(self, llm=None):
        return Contenido(self.cfg, llm or LLM({"provider": "mock"}), self.almacen)

    def instagram(self):
        return [a for a in self.cola.esperando() if a["tipo"] == "instagram"]


class TestBanco(Base):
    def test_todas_las_piezas_pasan_la_editora(self):
        equipo = self.equipo()
        todas = leer_banco(cargar("contenido", "banco-de-piezas").cuerpo)
        self.assertGreaterEqual(len(todas), 10)
        for p in todas:
            self.assertEqual(equipo.editora.revisar(p, p), [], p["tema"])
        self.assertEqual(len(equipo.banco), len(todas))
        self.assertEqual({p["formato"] for p in todas}, {"carrusel", "reel"})

    def test_el_banco_no_tiene_numeros_ni_precios(self):
        for p in self.equipo().banco:
            texto = p["posteo"] + p["guion"] + " ".join(x["titulo"] + x["texto"] for x in p["placas"])
            self.assertFalse(re.search(r"\d|\$|%", texto), p["tema"])


class TestContenidoDelDia(Base):
    def test_se_pide_por_chat_y_queda_en_aprobar(self):
        orq = Orquestador(self.cfg, LLM({"provider": "mock"}), self.almacen)
        agente, resp = orq.atender("Contenido de hoy para Instagram", MARTES)
        self.assertEqual(agente, "contenido")
        self.assertIn("Aprobar", resp)
        [a] = self.instagram()
        self.assertEqual(a["agente"], "contenido")
        self.assertIsNone(a["clienta_id"])
        for parte in ("TEXTO DEL POSTEO", "GUION PARA GRABAR", "CÓMO GRABARLO", "Pellegrini 593"):
            self.assertIn(parte, a["borrador"])
        self.assertLess(len(a["borrador"]), 4000)   # entra en lo que deja corregir el panel
        [p] = self.almacen.piezas()
        self.assertEqual((p["formato"], p["origen"], p["aprobacion_id"]), ("reel", "banco", a["id"]))

    def test_carrusel_trae_placas_cierre_y_guia_de_canva(self):
        self.equipo().preparar("un carrusel para instagram", MARTES)
        b = self.instagram()[0]["borrador"]
        self.assertIn("PLACAS PARA CANVA", b)
        self.assertIn("Coordiná tu evaluación", b)
        self.assertIn("#FBE4EA", b)

    def test_no_repite_el_mismo_dia_salvo_que_pida_otra(self):
        equipo = self.equipo()
        equipo.preparar("", MARTES)
        self.assertIn("ya está en Aprobar", equipo.preparar("contenido de hoy", MARTES))
        self.assertEqual(len(self.instagram()), 1)
        self.assertIn("Listo", equipo.preparar("otra idea para Instagram", MARTES))
        temas = [p["tema"] for p in self.almacen.piezas()]
        self.assertEqual(len(temas), 2)
        self.assertNotEqual(temas[0], temas[1])

    def test_aprobar_no_publica_nada(self):
        self.equipo().preparar("", MARTES)
        a = self.instagram()[0]
        self.cola.aprobar(a["id"], ANTONELA)
        self.assertEqual(self.almacen.novedades(), [])
        self.assertEqual(self.almacen.piezas()[0]["estado"], "aprobado")
        self.assertEqual(len(self.almacen.ultimas_aprobadas("instagram")), 1)
        self.assertIn("ya aprobaste", self.equipo().preparar("contenido de hoy", MARTES))

    def test_rota_temas_formato_del_dia_y_temporada(self):
        equipo = self.equipo()
        temas = []
        for i in range(6):
            dia = MARTES + timedelta(days=i)
            if dia.weekday() == 6:
                continue
            equipo.preparar("", dia)
            p = self.almacen.piezas(limite=1)[0]
            temas.append(p["tema"])
            esperado = {1: "reel", 3: "reel"}.get(dia.weekday(), "carrusel")
            self.assertEqual(p["formato"], esperado, dia)
            self.cola.aprobar(p["aprobacion_id"], ANTONELA)
        self.assertEqual(len(set(temas)), len(temas))
        self.assertIn("gift-card-fiestas", temas)   # diciembre: la gift card sale en la primera semana

    def test_la_gift_card_no_sale_fuera_de_temporada(self):
        equipo = self.equipo()
        for i in range(10):
            dia = datetime(2026, 3, 2, 9, 0) + timedelta(days=i)
            equipo.preparar("", dia)
            p = self.almacen.piezas(limite=1)[0]
            self.cola.aprobar(p["aprobacion_id"], ANTONELA)
        self.assertNotIn("gift-card-fiestas", [p["tema"] for p in self.almacen.piezas()])

    def test_pedido_puntual(self):
        self.equipo().preparar("haceme un reel sobre drenaje", MARTES)
        self.assertEqual(self.almacen.piezas()[0]["tema"], "drenaje-linfatico-que-es")

    def test_frena_si_hay_muchas_esperando(self):
        equipo = self.equipo()
        for _ in range(equipo.tope):
            equipo.preparar("otra", MARTES)
        self.assertEqual(len(self.instagram()), equipo.tope)
        self.assertIn("esperando en Aprobar", equipo.preparar("otra", MARTES))
        self.assertEqual(len(self.instagram()), equipo.tope)


class TestEditora(Base):
    def setUp(self):
        super().setUp()
        self.equipo_ = self.equipo()
        self.base = next(p for p in self.equipo_.banco if p["formato"] == "carrusel")

    def revisar(self, **cambios):
        return " | ".join(self.equipo_.editora.revisar(dict(self.base, **cambios), self.base))

    def test_frena_precios_numeros_y_promesas(self):
        self.assertIn("precios", self.revisar(posteo=self.base["posteo"] + " Hoy a $30000."))
        self.assertIn("números", self.revisar(posteo=self.base["posteo"] + " En 3 sesiones lo ves."))
        self.assertIn("no van", self.revisar(posteo=self.base["posteo"] + " Resultados garantizados."))
        self.assertIn("no van", self.revisar(posteo=self.base["posteo"] + " Te ayuda a bajar de peso."))

    def test_frena_formato(self):
        placas = [dict(self.base["placas"][0], titulo="Una portada que es demasiado larga para leer")] + self.base["placas"][1:]
        self.assertIn("portada", self.revisar(placas=placas))
        self.assertIn("placas", self.revisar(placas=self.base["placas"][:2]))
        self.assertIn("viñetas", self.revisar(placas=[dict(x, texto="- " + x["texto"]) for x in self.base["placas"]]))

    def test_tres_senales_de_ia_se_devuelven(self):
        texto = " Imaginate esto. Spoiler: ¿sabías que hay más?"
        self.assertIn("IA", self.revisar(posteo=self.base["posteo"] + texto))


class TestConIA(Base):
    def reel(self, llm):
        equipo = self.equipo(llm)
        resp = equipo.preparar("un reel sobre drenaje", MARTES)
        return resp, self.almacen.piezas()[0], self.instagram()[0]["borrador"]

    def test_version_nueva_que_pasa_la_revision(self):
        llm = IAFalsa(["Acá va: " + REEL_BUENO])
        resp, pieza, borrador = self.reel(llm)
        self.assertEqual(pieza["origen"], "ia")
        self.assertIn("sin recetas iguales", borrador)
        self.assertNotIn("Ojo", resp)
        pedido = json.loads(llm.llamadas[0])
        self.assertEqual(pedido["formato"], "reel")
        self.assertIn("pieza_base", pedido)

    def test_la_editora_devuelve_y_la_segunda_pasa(self):
        mala = json.loads(REEL_BUENO)
        mala["posteo"] += " Cada sesión sale $40000 y es garantizado."
        llm = IAFalsa([json.dumps(mala), REEL_BUENO])
        _, pieza, _ = self.reel(llm)
        self.assertEqual(pieza["origen"], "ia")
        self.assertIn("la_editora_te_devolvio_esto", json.loads(llm.llamadas[1]))
        self.assertTrue(any(a["accion"] == "la editora devolvió una pieza" for a in self.almacen.actividad()))

    def test_si_no_pasa_en_dos_vueltas_usa_la_base_y_avisa(self):
        llm = IAFalsa(["no es json", "{\"posteo\": \"corto\"}", "Promo 50% off"])
        resp, pieza, borrador = self.reel(llm)
        self.assertEqual(len(llm.llamadas), 3)
        self.assertEqual(pieza["origen"], "banco")
        self.assertIn("versión base", resp)
        self.assertNotIn("50", borrador)

    def test_si_la_ia_falla_usa_la_base(self):
        resp, pieza, _ = self.reel(IAFalsa([LLMError("x")]))
        self.assertEqual(pieza["origen"], "banco")
        self.assertIn("versión base", resp)


class TestTareaDiaria(Base):
    def test_apagada_de_lunes_a_sabado_y_se_puede_probar(self):
        [c] = [c for c in cargar_crons() if c["id"] == "contenido_diario"]
        self.assertFalse(c["activo"])
        self.assertEqual(c["dias"], [0, 1, 2, 3, 4, 5])
        self.assertEqual(c["destino"], "aprobaciones")
        orq = Orquestador(self.cfg, LLM({"provider": "mock"}), self.almacen)
        agenda = AgendaAutomatica(cargar_crons(), self.almacen, tareas_del_sistema(orq))
        self.assertEqual(agenda.tick(MARTES.replace(hour=8, minute=0)), [])   # apagada: no corre sola
        estado, resumen = agenda.correr("contenido_diario", MARTES, a_mano=True)
        self.assertEqual(estado, "ok")
        self.assertIn("Aprobar", resumen)
        self.assertEqual(len(self.instagram()), 1)


class TestBaseVieja(unittest.TestCase):
    def test_una_base_de_antes_acepta_instagram_sin_perder_nada(self):
        with tempfile.TemporaryDirectory() as tmp:
            ruta = Path(tmp) / "vieja.db"
            db = sqlite3.connect(str(ruta))
            db.executescript("""
                CREATE TABLE clientas (id INTEGER PRIMARY KEY AUTOINCREMENT, nombre TEXT NOT NULL DEFAULT '',
                    telefono TEXT NOT NULL DEFAULT '', telefono_clave TEXT NOT NULL UNIQUE, origen TEXT NOT NULL DEFAULT '',
                    fecha_alta TEXT NOT NULL, ultima_visita TEXT, creado TEXT NOT NULL, actualizado TEXT NOT NULL);
                CREATE TABLE aprobaciones (id INTEGER PRIMARY KEY AUTOINCREMENT, agente TEXT NOT NULL,
                    clienta_id INTEGER REFERENCES clientas (id),
                    tipo TEXT NOT NULL DEFAULT 'mensaje' CHECK (tipo IN ('mensaje', 'web')),
                    borrador TEXT NOT NULL, texto_final TEXT,
                    estado TEXT NOT NULL DEFAULT 'esperando' CHECK (estado IN ('esperando', 'aprobado', 'descartado')),
                    creado TEXT NOT NULL, decidido TEXT, decidido_por TEXT);
                INSERT INTO aprobaciones (agente, tipo, borrador, estado, creado) VALUES ('actualizacion_web', 'web', 'hola', 'esperando', '2026-12-01');
            """)
            db.commit()
            db.close()
            almacen = AlmacenLocal(ruta)
            try:
                self.assertEqual(almacen.aprobacion(1)["borrador"], "hola")
                id_ = ColaAprobaciones(almacen).pedir("contenido", "una pieza", tipo="instagram")
                self.assertEqual(almacen.aprobacion(id_)["tipo"], "instagram")
                self.assertEqual(almacen.contar_aprobaciones("esperando", "instagram"), 1)
                self.assertEqual(almacen.db.execute("PRAGMA foreign_key_check").fetchall(), [])
            finally:
                almacen.cerrar()


if __name__ == "__main__":
    unittest.main()
