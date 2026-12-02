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
    def test_contenido_de_hoy_deja_3_publicaciones_distintas(self):
        orq = Orquestador(self.cfg, LLM({"provider": "mock"}), self.almacen)
        agente, resp = orq.atender("Contenido de hoy para Instagram", MARTES)
        self.assertEqual(agente, "contenido")
        self.assertIn("Aprobar", resp)
        piezas = self.almacen.piezas()
        self.assertEqual(sorted(p["formato"] for p in piezas), ["carrusel", "reel_texto", "video_hablado"])
        self.assertEqual(len({p["tema"] for p in piezas}), 3)              # temas distintos
        aprob = self.instagram()
        self.assertEqual(len(aprob), 3)                                     # cada una por separado
        self.assertEqual({p["aprobacion_id"] for p in piezas}, {a["id"] for a in aprob})
        for a in aprob:
            self.assertEqual(a["agente"], "contenido")
            self.assertIsNone(a["clienta_id"])
            self.assertIn("TEXTO DEL POSTEO", a["borrador"])
            self.assertIn("Pellegrini 593", a["borrador"])
            self.assertLess(len(a["borrador"]), 4000)   # entra en lo que deja corregir el panel
        por_formato = {p["formato"]: self.almacen.aprobacion(p["aprobacion_id"])["borrador"] for p in piezas}
        self.assertIn("TEXTO DE LAS PLACAS", por_formato["carrusel"])
        self.assertIn("Descargar las placas", por_formato["carrusel"])
        self.assertIn("PANTALLAS DEL REEL", por_formato["reel_texto"])
        self.assertIn("CÓMO ARMARLO", por_formato["reel_texto"])
        self.assertIn("GUION PARA GRABAR", por_formato["video_hablado"])
        self.assertIn("CÓMO GRABARLO", por_formato["video_hablado"])

    def test_el_carrusel_guarda_sus_placas_y_la_foto(self):
        self.equipo().preparar("", MARTES)
        [p] = [p for p in self.almacen.piezas() if p["formato"] == "carrusel"]
        datos = self.almacen.pieza_de_aprobacion(p["aprobacion_id"])["datos"]
        self.assertEqual(datos["placas"][0]["tipo"], "portada")
        self.assertEqual(datos["placas"][-1]["tipo"], "cierre")
        self.assertIn("Coordiná tu evaluación", datos["placas"][-1]["titulo"])
        self.assertEqual(datos["foto"], "gift-card")                # diciembre: la gift card, con su foto
        self.assertEqual(datos["placas"][0]["foto"], "gift-card")
        [v] = [p for p in self.almacen.piezas() if p["formato"] == "video_hablado"]
        dv = self.almacen.pieza_de_aprobacion(v["aprobacion_id"])["datos"]
        self.assertIn(dv["foto"], ("gabinete-masajes", "gabinete-aparatologia", "sala-de-espera"))
        self.assertNotIn("placas", dv)

    def test_no_repite_el_mismo_dia_salvo_que_pida_otra(self):
        equipo = self.equipo()
        equipo.preparar("", MARTES)
        self.assertIn("ya están hechas", equipo.preparar("contenido de hoy", MARTES))
        self.assertEqual(len(self.instagram()), 3)
        self.assertIn("otra publicación", equipo.preparar("otra idea para Instagram", MARTES))
        temas = [p["tema"] for p in self.almacen.piezas()]
        self.assertEqual(len(temas), 4)
        self.assertEqual(len(set(temas)), 4)

    def test_si_descarto_una_el_paquete_la_completa(self):
        equipo = self.equipo()
        equipo.preparar("", MARTES)
        [r] = [p for p in self.almacen.piezas() if p["formato"] == "reel_texto"]
        self.cola.descartar(r["aprobacion_id"], ANTONELA)
        self.assertIn("reel de texto", equipo.preparar("contenido de hoy", MARTES))
        hoy = [p for p in self.almacen.piezas() if p["estado"] != "descartado"]
        self.assertEqual(sorted(p["formato"] for p in hoy), ["carrusel", "reel_texto", "video_hablado"])
        self.assertEqual(len({p["tema"] for p in hoy}), 3)

    def test_aprobar_no_publica_nada(self):
        self.equipo().preparar("", MARTES)
        for a in self.instagram():
            self.cola.aprobar(a["id"], ANTONELA)
        self.assertEqual(self.almacen.novedades(), [])
        self.assertEqual({p["estado"] for p in self.almacen.piezas()}, {"aprobado"})
        self.assertEqual(len(self.almacen.ultimas_aprobadas("instagram")), 3)
        self.assertIn("ya están hechas", self.equipo().preparar("contenido de hoy", MARTES))

    def test_rota_temas_sin_repetir_y_temporada(self):
        equipo = self.equipo()
        dias = []
        for i in range(2):
            equipo.preparar("", MARTES + timedelta(days=i))
            dias.append([p for p in self.almacen.piezas(limite=3)])
            for p in dias[-1]:
                self.cola.aprobar(p["aprobacion_id"], ANTONELA)
        temas = [p["tema"] for d in dias for p in d]
        self.assertEqual(len(set(temas)), 6)            # dos días: 6 temas distintos
        self.assertIn("gift-card-fiestas", temas)       # diciembre: la gift card sale primero

    def test_la_gift_card_no_sale_fuera_de_temporada(self):
        equipo = self.equipo()
        for i in range(6):
            equipo.preparar("", datetime(2026, 3, 2, 9, 0) + timedelta(days=i))
            for a in self.instagram():
                self.cola.aprobar(a["id"], ANTONELA)
        self.assertNotIn("gift-card-fiestas", [p["tema"] for p in self.almacen.piezas()])

    def test_pedido_puntual(self):
        self.equipo().preparar("haceme un video sobre drenaje", MARTES)
        [p] = self.almacen.piezas()
        self.assertEqual((p["tema"], p["formato"]), ("drenaje-linfatico-que-es", "video_hablado"))
        self.equipo().preparar("un reel de texto", MARTES)
        self.assertEqual(self.almacen.piezas(limite=1)[0]["formato"], "reel_texto")
        self.equipo().preparar("algo de maderoterapia", MARTES)
        p = self.almacen.piezas(limite=1)[0]
        self.assertEqual((p["tema"], p["formato"]), ("maderoterapia-que-es", "carrusel"))

    def test_frena_si_hay_muchas_esperando(self):
        equipo = self.equipo()
        self.assertEqual(equipo.tope, 9)
        for _ in range(equipo.tope):
            equipo.preparar("otra", MARTES)
        self.assertEqual(len(self.instagram()), equipo.tope)
        self.assertIn("esperando en Aprobar", equipo.preparar("otra", MARTES))
        self.assertIn("esperando en Aprobar", equipo.preparar("", MARTES + timedelta(days=1)))
        self.assertEqual(len(self.instagram()), equipo.tope)

    def test_el_paquete_no_pasa_el_tope(self):
        equipo = self.equipo()
        for _ in range(equipo.tope - 1):
            equipo.preparar("otra", MARTES)
        equipo.preparar("", MARTES + timedelta(days=1))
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
        self.assertEqual(len(self.instagram()), 3)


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


    def test_una_base_de_antes_acepta_los_formatos_nuevos_sin_perder_nada(self):
        with tempfile.TemporaryDirectory() as tmp:
            ruta = Path(tmp) / "vieja.db"
            db = sqlite3.connect(str(ruta))
            db.executescript("""
                CREATE TABLE piezas_contenido (id INTEGER PRIMARY KEY AUTOINCREMENT, fecha TEXT NOT NULL,
                    tema TEXT NOT NULL, titulo TEXT NOT NULL, pilar TEXT NOT NULL DEFAULT '', molde TEXT NOT NULL DEFAULT '',
                    formato TEXT NOT NULL CHECK (formato IN ('carrusel', 'reel')),
                    origen TEXT NOT NULL CHECK (origen IN ('banco', 'ia')),
                    aprobacion_id INTEGER, creado TEXT NOT NULL);
                INSERT INTO piezas_contenido (fecha, tema, titulo, formato, origen, creado)
                    VALUES ('2026-11-30', 'drenaje-linfatico-que-es', 'Drenaje', 'reel', 'banco', '2026-11-30');
            """)
            db.commit()
            db.close()
            almacen = AlmacenLocal(ruta)
            try:
                [vieja] = almacen.piezas()
                self.assertEqual((vieja["tema"], vieja["formato"], vieja["datos"]), ("drenaje-linfatico-que-es", "reel", "{}"))
                id_ = ColaAprobaciones(almacen).pedir("contenido", "una pieza", tipo="instagram")
                almacen.guardar_pieza("2026-12-01", "x", "X", "", "", "video_hablado", "banco", id_, {"foto": "recepcion"})
                self.assertEqual(almacen.pieza_de_aprobacion(id_)["datos"], {"foto": "recepcion"})
                self.assertEqual(len(almacen.piezas()), 2)
            finally:
                almacen.cerrar()


if __name__ == "__main__":
    unittest.main()
