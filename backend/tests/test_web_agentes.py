"""Pruebas de: cerrar/abrir horarios por chat, disponibilidad, agentes de la web (Actualización y Jefe de web)
y lo público de la web (próximos días, novedades, preguntas frecuentes, clics, robots). Base temporal."""
import tempfile
import unittest
from datetime import date, datetime
from pathlib import Path

from app.approvals import ColaAprobaciones
from app.cierres import fechas_del_texto, franja_del_texto
from app.config import load_config
from app.disponibilidad import proximos_dias
from app.llm import LLM
from app.negocio import cargar_negocio
from app.orchestrator import HORARIOS, NO_LO_HACE, Orquestador
from app.skills import normalizar
from app.storage import ANTONELA, AlmacenLocal, PermisoDenegado

LUNES = datetime(2026, 11, 30, 23, 0)   # lunes 30/11/2026


class Base(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.almacen = AlmacenLocal(Path(self.tmp.name) / "test.db")
        cargar_negocio(self.almacen)
        self.orq = Orquestador(load_config(), LLM({"provider": "mock"}), self.almacen)

    def tearDown(self):
        self.almacen.cerrar()
        self.tmp.cleanup()

    def dia(self, iso):
        return next(d for d in proximos_dias(self.almacen, LUNES.date(), 40) if d["fecha"] == iso)


class TestEntenderFechas(unittest.TestCase):
    hoy = date(2026, 11, 30)   # lunes

    def f(self, texto):
        return [x.isoformat() for x in fechas_del_texto(normalizar(texto), self.hoy)]

    def test_dias_de_la_semana_y_palabras(self):
        self.assertEqual(self.f("el jueves no atiendo"), ["2026-12-03"])
        self.assertEqual(self.f("mañana no atiendo"), ["2026-12-01"])
        self.assertEqual(self.f("pasado mañana cierro"), ["2026-12-02"])
        self.assertEqual(self.f("el lunes que viene no atiendo"), ["2026-12-07"])

    def test_fechas_y_rangos(self):
        self.assertEqual(self.f("el 24/12 no atiendo"), ["2026-12-24"])
        self.assertEqual(self.f("el 5 de enero no atiendo"), ["2027-01-05"])
        self.assertEqual(len(self.f("del 24/12 al 26/12 no atiendo")), 3)

    def test_manana_a_la_manana_no_confunde(self):
        self.assertEqual(self.f("el jueves a la mañana no atiendo"), ["2026-12-03"])

    def test_franjas(self):
        self.assertEqual(franja_del_texto("cerra de 15 a 19"), ("15:00", "19:00"))
        self.assertEqual(franja_del_texto("el sabado cierro a las 13"), ("13:00", "cierre"))
        self.assertEqual(franja_del_texto("el viernes abro a las 12"), ("apertura", "12:00"))
        self.assertEqual(franja_del_texto("no atiendo a la tarde"), ("13:00", "cierre"))
        self.assertEqual(franja_del_texto("no atiendo"), (None, None))


class TestCerrarHorarios(Base):
    def test_cierra_dia_entero_y_lo_ve_la_web(self):
        agente, resp = self.orq.atender("El jueves no atiendo", LUNES)
        self.assertEqual(agente, HORARIOS)
        self.assertIn("cerré el jueves 3/12 todo el día", resp)
        self.assertEqual(self.dia("2026-12-03")["estado"], "cerrado")
        self.assertTrue(self.dia("2026-12-03")["cerrado_por_antonela"])

    def test_cierra_una_franja(self):
        self.orq.atender("mañana cerrá de 15 a 19", LUNES)
        d = self.dia("2026-12-01")
        self.assertEqual(d["estado"], "parcial")
        self.assertEqual(d["franjas"], [{"desde": "10:00", "hasta": "15:00"}])

    def test_no_toca_turnos_y_avisa(self):
        c = self.almacen.insertar_clienta({"nombre": "Ana", "telefono": "2804000001"})
        t = self.almacen.crear_turno_pendiente(c, self.almacen.servicios()[0]["id"], "2026-12-03T11:00", "agenda")
        _, resp = self.orq.atender("el jueves no atiendo", LUNES)
        self.assertIn("Ana", resp)
        self.assertIn("No los toqué", resp)
        self.assertEqual(self.almacen.turno(t)["estado"], "pendiente")

    def test_volver_a_abrir_sin_borrar(self):
        self.orq.atender("el jueves no atiendo", LUNES)
        _, resp = self.orq.atender("volvé a abrir el jueves", LUNES)
        self.assertIn("volví a abrir", resp)
        self.assertEqual(self.dia("2026-12-03")["estado"], "abierto")
        self.assertEqual(self.almacen._varios("SELECT COUNT(*) n FROM bloqueos")[0]["n"], 1)   # sigue guardado

    def test_sin_dia_pregunta(self):
        _, resp = self.orq.atender("cerrá la agenda", LUNES)
        self.assertIn("¿Qué día?", resp)

    def test_domingo_ya_cerrado(self):
        _, resp = self.orq.atender("el domingo no atiendo", LUNES)
        self.assertIn("ya estaba cerrado", resp)

    def test_cancelar_turnos_sigue_siendo_solo_de_ella(self):
        agente, resp = self.orq.atender("Cancelá los turnos del jueves", LUNES)
        self.assertEqual(agente, NO_LO_HACE)
        self.assertIn("el jueves no atiendo", resp)

    def test_consultar_cerrados(self):
        self.orq.atender("el jueves no atiendo", LUNES)
        _, resp = self.orq.atender("¿Qué días tengo cerrado?", LUNES)
        self.assertIn("jueves 3/12 (todo el día)", resp)

    def test_solo_antonela_cierra(self):
        with self.assertRaises(PermisoDenegado):
            self.almacen.cerrar_horario("2026-12-03", None, None, "agenda")

    def test_actividad_sin_texto(self):
        self.orq.atender("el jueves no atiendo porque tengo turno con el médico", LUNES)
        self.assertNotIn("médico", str(self.almacen.actividad()))


class TestAgentesWeb(Base):
    def test_novedad_va_a_aprobar_y_se_publica_con_el_ok(self):
        agente, resp = self.orq.atender("Publicá en la web que tenemos gift cards para las fiestas", LUNES)
        self.assertEqual(agente, "actualizacion_web")
        self.assertIn("Aprobar", resp)
        self.assertEqual(self.almacen.novedades(), [])   # todavía no está en la web
        a = ColaAprobaciones(self.almacen).esperando()[0]
        self.assertEqual(a["tipo"], "web")
        ColaAprobaciones(self.almacen).aprobar(a["id"], ANTONELA)
        self.assertEqual(self.almacen.novedades()[0]["texto"], "Tenemos gift cards para las fiestas.")

    def test_novedad_descartada_no_se_publica(self):
        self.orq.atender("Publicá en la web que tenemos gift cards", LUNES)
        a = ColaAprobaciones(self.almacen).esperando()[0]
        ColaAprobaciones(self.almacen).descartar(a["id"], ANTONELA)
        self.assertEqual(self.almacen.novedades(), [])

    def test_la_ia_no_puede_agregar_precios(self):
        agente = self.orq.especialistas["actualizacion_web"]

        class IAInventa:
            activo = True

            def complete(self, s, u, fallback=""):
                return "¡Gift cards con 50% off a $1000!"
        agente.llm = IAInventa()
        self.assertEqual(agente.redactar("Tenemos gift cards."), "Tenemos gift cards.")

    def test_pedido_sin_texto(self):
        _, resp = self.orq.atender("publicá en la web", LUNES)
        self.assertIn("¿Qué querés que diga la web?", resp)

    def test_jefe_de_web_revisa(self):
        agente, resp = self.orq.atender("Revisá la web", LUNES)
        self.assertEqual(agente, "jefe_web")
        self.assertIn("Google Maps", resp)
        self.assertIn("Pedí tu turno", resp)

    def test_sacar_novedad_solo_ella(self):
        self.orq.atender("Publicá en la web que tenemos gift cards", LUNES)
        cola = ColaAprobaciones(self.almacen)
        cola.aprobar(cola.esperando()[0]["id"], ANTONELA)
        n = self.almacen.novedades()[0]["id"]
        with self.assertRaises(PermisoDenegado):
            self.almacen.sacar_novedad(n, "actualizacion_web")
        self.assertTrue(self.almacen.sacar_novedad(n, ANTONELA))
        self.assertEqual(self.almacen.novedades(), [])


class TestPromos(Base):
    MARTES = datetime(2026, 12, 1, 9, 0)

    def pedir_y_aprobar(self, texto):
        agente, resp = self.orq.atender(texto, self.MARTES)
        cola = ColaAprobaciones(self.almacen)
        for a in cola.esperando():
            cola.aprobar(a["id"], ANTONELA)
        return agente, resp

    def test_promo_de_hoy(self):
        agente, resp = self.pedir_y_aprobar("La promo de hoy es masajes con 20% off")
        self.assertEqual(agente, "actualizacion_web")
        self.assertIn("solo por hoy", resp)
        p = self.almacen.novedades(clase="promo")[0]
        self.assertEqual((p["texto"], p["vence"]), ("Masajes con 20% off.", "2026-12-01"))

    def test_promo_hasta_un_dia_aunque_hable_de_precio(self):
        agente, resp = self.pedir_y_aprobar("Promo hasta el sábado: drenaje + masaje reductor a precio especial")
        self.assertEqual(agente, "actualizacion_web")
        self.assertEqual(self.almacen.novedades(clase="promo")[0]["vence"], "2026-12-05")

    def test_promo_de_la_semana(self):
        self.pedir_y_aprobar("promo de esta semana: aparatología rostro con 15% de descuento")
        self.assertEqual(self.almacen.novedades(clase="promo")[0]["vence"], "2026-12-06")

    def test_vencida_no_aparece(self):
        self.pedir_y_aprobar("La promo de hoy es masajes con 20% off")
        self.assertEqual(len(self.almacen.novedades(clase="promo", vigentes_desde="2026-12-01")), 1)
        self.assertEqual(self.almacen.novedades(clase="promo", vigentes_desde="2026-12-02"), [])

    def test_sin_ok_no_se_publica(self):
        self.orq.atender("La promo de hoy es masajes con 20% off", self.MARTES)
        self.assertEqual(self.almacen.novedades(clase="promo"), [])

    def test_promo_no_se_mezcla_con_novedades(self):
        self.pedir_y_aprobar("La promo de hoy es masajes con 20% off")
        self.assertEqual(self.almacen.novedades(clase="novedad"), [])


try:
    from fastapi.testclient import TestClient
    from app.api import crear_app, horario_en_palabras
    from app.credentials import nueva_clave
    HAY_API = True
except ImportError:
    HAY_API = False


@unittest.skipUnless(HAY_API, "faltan las dependencias de la API (usar .venv)")
class TestWebPublica(Base):
    def setUp(self):
        super().setUp()
        self.c = TestClient(crear_app(load_config(), self.almacen, secreto="s" * 40, clave_cifrado=nueva_clave()))

    def test_proximos_dias_y_preguntas(self):
        d = self.c.get("/api/v1/publico").json()
        self.assertEqual(len(d["proximos_dias"]), 14)
        preguntas = " ".join(p["pregunta"] + p["respuesta"] for p in d["preguntas"])
        self.assertIn("Pellegrini 593", preguntas)
        self.assertIn("$75.000", preguntas)
        self.assertIn("se definen en la evaluación", preguntas)

    def test_publico_trae_promos_vigentes(self):
        from app.crons import ahora_argentina
        hoy = ahora_argentina().replace(tzinfo=None)
        self.orq.atender("La promo de hoy es masajes con 20% off", hoy)
        cola = ColaAprobaciones(self.almacen)
        cola.aprobar(cola.esperando()[0]["id"], ANTONELA)
        d = self.c.get("/api/v1/publico").json()
        self.assertEqual([p["texto"] for p in d["promociones"]], ["Masajes con 20% off."])
        self.assertEqual(d["novedades"], [])

    def test_horario_en_palabras(self):
        self.assertEqual(horario_en_palabras(self.almacen.horario()),
                         "lunes a viernes de 10:00 a 19:00 y sábado de 10:00 a 16:00")

    def test_pagina_con_preguntas_y_seo(self):
        html = self.c.get("/").text
        self.assertIn('"@type": "FAQPage"', html)
        self.assertIn('<details class="pregunta', html)
        self.assertIn("Criolipólisis en Trelew", html)
        self.assertNotIn("<!--PREGUNTAS-->", html)

    def test_clic_se_cuenta_sin_datos(self):
        self.c.post("/api/v1/publico/clic", json={"donde": "portada"})
        filas = [a for a in self.almacen.actividad() if a["actor"] == "web"]
        self.assertEqual(len(filas), 1)
        self.assertEqual(filas[0]["referencia"], "portada")
        self.assertEqual(self.c.post("/api/v1/publico/clic", json={"donde": "<script>"}).status_code, 422)

    def test_clics_con_limite(self):
        for _ in range(30):
            self.c.post("/api/v1/publico/clic", json={"donde": "portada"})
        self.assertEqual(len([a for a in self.almacen.actividad(limite=100) if a["actor"] == "web"]), 10)

    def test_robots_y_sitemap(self):
        r = self.c.get("/robots.txt").text
        self.assertIn("Disallow: /panel", r)
        self.assertEqual(self.c.get("/sitemap.xml").status_code, 404)   # sin dominio todavía

    def test_panel_no_se_indexa(self):
        self.assertIn('content="noindex', self.c.get("/panel").text)


if __name__ == "__main__":
    unittest.main()
