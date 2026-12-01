"""Pruebas de IT-13 (datos del negocio) e IT-11 (tareas automáticas). Base temporal que se borra sola."""
import tempfile
import unittest
from datetime import datetime
from pathlib import Path

from app.config import load_config
from app.crons import ARGENTINA, AgendaAutomatica, cargar_crons, tareas_del_sistema
from app.llm import LLM
from app.negocio import cargar_negocio
from app.orchestrator import Orquestador
from app.storage import ANTONELA, AlmacenError, AlmacenLocal, PermisoDenegado


class Base(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.almacen = AlmacenLocal(Path(self.tmp.name) / "test.db")

    def tearDown(self):
        self.almacen.cerrar()
        self.tmp.cleanup()


class TestNegocio(Base):
    def test_carga_lo_que_sabemos(self):
        hecho = cargar_negocio(self.almacen)
        self.assertEqual(hecho, {"servicios": 3, "packs": 6, "horario": 6, "pautas": 4})
        precios = {s["nombre"]: s["precio"] for s in self.almacen.servicios()}
        self.assertEqual(precios, {"Aparatología": 75000, "Aparatología rostro": 65000, "Masajes": 60000})
        self.assertTrue(all(p["descuento_pct"] == 10 for p in self.almacen.packs()))
        self.assertNotIn(6, [h["dia_semana"] for h in self.almacen.horario()])   # domingo cerrado

    def test_no_pisa_lo_que_cambio_antonela(self):
        cargar_negocio(self.almacen)
        self.almacen.guardar_pauta("cambios", "Texto de Antonela", ANTONELA)
        self.assertEqual(cargar_negocio(self.almacen), {"servicios": 0, "packs": 0, "horario": 0, "pautas": 0})
        self.assertEqual(self.almacen.pautas()["cambios"], "Texto de Antonela")

    def test_solo_antonela_toca_pautas_horario_y_packs(self):
        with self.assertRaises(PermisoDenegado):
            self.almacen.guardar_pauta("sena", "x", "recepcionista")
        with self.assertRaises(PermisoDenegado):
            self.almacen.guardar_horario(0, "10:00", "19:00", "agenda")
        with self.assertRaises(PermisoDenegado):
            self.almacen.insertar_pack(1, 4, 50, "no_vuelven")

    def test_horario_invalido(self):
        with self.assertRaises(AlmacenError):
            self.almacen.guardar_horario(0, "19:00", "10:00", ANTONELA)


class TestCrons(Base):
    def setUp(self):
        super().setUp()
        self.orq = Orquestador(load_config(), LLM({"provider": "mock"}), self.almacen)
        self.lunes_830 = datetime(2026, 12, 7, 8, 30, tzinfo=ARGENTINA)

    def agenda(self, crons=None):
        return AgendaAutomatica(crons or cargar_crons(), self.almacen, tareas_del_sistema(self.orq))

    def test_todas_arrancan_apagadas(self):
        crons = cargar_crons()
        self.assertTrue(crons)
        self.assertFalse(any(c["activo"] for c in crons))
        self.assertEqual(self.agenda().tick(self.lunes_830), [])

    def test_prendida_corre_una_sola_vez(self):
        crons = [dict(c, activo=True) for c in cargar_crons() if c["id"] == "reporte_diario"]
        ag = self.agenda(crons)
        self.assertEqual(ag.tick(self.lunes_830), [("reporte_diario", "ok")])
        self.assertEqual(ag.tick(self.lunes_830), [])
        self.assertEqual(ag.tick(datetime(2026, 12, 7, 8, 31, tzinfo=ARGENTINA)), [])

    def test_no_corre_el_domingo(self):
        crons = [dict(c, activo=True) for c in cargar_crons() if c["id"] == "reporte_diario"]
        self.assertEqual(self.agenda(crons).tick(datetime(2026, 12, 6, 8, 30, tzinfo=ARGENTINA)), [])

    def test_a_mano_aunque_este_apagada(self):
        estado, resumen = self.agenda().correr("reporte_diario", self.lunes_830, a_mano=True)
        self.assertEqual(estado, "ok")
        self.assertIn("esperando tu OK", resumen)
        # una prueba a mano no cuenta como la corrida automática del día
        self.assertFalse(self.almacen.ya_corrio("reporte_diario", "2026-12-07 08:30"))

    def test_agente_sin_armar_se_saltea(self):
        estado, resumen = self.agenda().correr("recordatorios_manana", self.lunes_830, a_mano=True)
        self.assertEqual(estado, "salteado")
        self.assertIn("todavía no está armado", resumen)

    def test_error_se_anota_sin_detalles_y_sigue(self):
        def rompe(ahora):
            raise ValueError("dato privado 2804000001")
        crons = [dict(c, activo=True) for c in cargar_crons() if c["id"] in ("reporte_diario",)]
        crons.append(dict(crons[0], id="otra"))
        ag = AgendaAutomatica(crons, self.almacen,
                              {"reporte_diario": rompe, "otra": lambda a: "bien"})
        self.assertEqual(sorted(ag.tick(self.lunes_830)), [("otra", "ok"), ("reporte_diario", "error")])
        todo = str(self.almacen.corridas()) + str(self.almacen.actividad())
        self.assertNotIn("2804000001", todo)
        self.assertIn("falló una tarea automática", todo)


if __name__ == "__main__":
    unittest.main()
