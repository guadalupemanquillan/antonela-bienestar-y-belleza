"""Pruebas de la base (M0): adaptador de modelo, base local, cola de aprobaciones y Orquestador.

Usan una base temporal que se borra sola. Los datos de prueba son inventados y no quedan
en ningún lado. Correr desde backend/:
  python -m unittest discover -s tests
"""
import tempfile
import unittest
from datetime import datetime, timedelta
from pathlib import Path

from app.approvals import ColaAprobaciones, YaDecidida
from app.config import load_config, modelo_de
from app.llm import LLM, LLMError
from app.orchestrator import NO_LO_HACE, REPORTE, Orquestador
from app.storage import (ANTONELA, AlmacenError, AlmacenLocal, ClientaRepetida, PermisoDenegado,
                         clave_telefono, crear_almacen)


class Base(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.cfg = load_config()
        self.almacen = AlmacenLocal(Path(self.tmp.name) / "test.db")
        self.cola = ColaAprobaciones(self.almacen)
        self.orq = Orquestador(self.cfg, LLM({"provider": "mock"}), self.almacen)

    def tearDown(self):
        self.almacen.cerrar()
        self.tmp.cleanup()

    def turno_de_prueba(self, nombre="Prueba", telefono="2804000001", dias=1):
        c = self.almacen.insertar_clienta({"nombre": nombre, "telefono": telefono, "origen": "prueba"})
        s = self.almacen.servicios()
        s = s[0]["id"] if s else self.almacen.insertar_servicio({"nombre": "servicio de prueba"}, ANTONELA)
        inicio = (datetime.now() + timedelta(days=dias)).strftime("%Y-%m-%dT11:00")
        return self.almacen.crear_turno_pendiente(c, s, inicio, "agenda")


class TestLLM(unittest.TestCase):
    def test_mock_devuelve_respaldo(self):
        self.assertEqual(LLM({"provider": "mock"}).complete("s", "u", fallback="x"), "x")

    def test_mock_no_esta_activo(self):
        self.assertFalse(LLM({"provider": "mock"}).activo)

    def test_proveedor_desconocido_falla_claro(self):
        with self.assertRaises(LLMError):
            LLM({"provider": "otro"}).complete("s", "u")

    def test_compatible_sin_key_falla_claro(self):
        llm = LLM({"provider": "openai_compatible", "model": "m", "base_url": "http://x",
                   "api_key_env": "NO_EXISTE_ESTA_VARIABLE_123"})
        with self.assertRaises(LLMError):
            llm.complete("s", "u")

    def test_config_arranca_en_mock(self):
        self.assertEqual(modelo_de(load_config())["provider"], "mock")

    def test_modelo_propio_de_un_agente(self):
        cfg = {"model_default": {"provider": "mock", "model": "a"},
               "agents": {"agenda": {"model": {"model": "b"}}}}
        self.assertEqual(modelo_de(cfg, "agenda")["model"], "b")
        self.assertEqual(modelo_de(cfg, "datos")["model"], "a")


class TestAlmacen(Base):
    def test_arranca_vacia(self):
        self.assertEqual(self.almacen.contar_clientas(), 0)
        self.assertEqual(self.almacen.servicios(), [])
        self.assertEqual(self.almacen.pautas(), {})
        self.assertEqual(self.almacen.horario(), [])
        self.assertEqual(self.almacen.aprobaciones(), [])
        self.assertEqual(self.almacen.actividad(), [])

    def test_no_existe_funcion_para_borrar_enviar_ni_cobrar(self):
        prohibidas = ("borr", "delet", "elimin", "envi", "send", "cobr", "pag", "devol", "reemb", "refund", "transf")
        # DEC-12: la base solo ANOTA un pago de gift card que Mercado Pago ya confirmó. Son estas 3 y ninguna más;
        # sigue sin existir nada para cobrar, devolver ni mover plata.
        anotan_pagos_de_mp = {"anotar_pago_no_aprobado", "gift_card_por_pago", "marcar_gift_card_pagada"}
        for objeto in (self.almacen, self.cola):
            nombres = [n for n in dir(objeto) if any(p in n.lower() for p in prohibidas) and n not in anotan_pagos_de_mp]
            self.assertEqual(nombres, [], objeto)

    def test_clienta_repetida_por_telefono(self):
        self.almacen.insertar_clienta({"nombre": "A", "telefono": "+54 9 280 400-0001"})
        with self.assertRaises(ClientaRepetida):
            self.almacen.insertar_clienta({"nombre": "B", "telefono": "2804000001"})

    def test_clave_telefono(self):
        self.assertEqual(clave_telefono("+54 9 280 400-0001"), "2804000001")
        self.assertEqual(clave_telefono(""), "")

    def test_solo_antonela_carga_precios(self):
        with self.assertRaises(PermisoDenegado):
            self.almacen.insertar_servicio({"nombre": "x", "precio": 1}, "recepcionista")

    def test_turno_nuevo_queda_pendiente(self):
        t = self.almacen.turno(self.turno_de_prueba())
        self.assertEqual((t["estado"], t["sena"], t["confirmo_clienta"]), ("pendiente", "pendiente", 0))

    def test_agente_no_puede_tocar_turnos(self):
        id_ = self.turno_de_prueba()
        for agente in ("agenda", "recordatorios", "orquestador", ""):
            for estado in ("confirmado", "cancelado", "ausente"):
                with self.assertRaises(PermisoDenegado):
                    self.almacen.cambiar_estado_turno(id_, estado, agente)
            with self.assertRaises(PermisoDenegado):
                self.almacen.marcar_sena_recibida(id_, agente)
        self.assertEqual(self.almacen.turno(id_)["estado"], "pendiente")

    def test_antonela_confirma_mueve_y_marca_sena(self):
        id_ = self.turno_de_prueba()
        self.almacen.marcar_sena_recibida(id_, ANTONELA)
        self.almacen.cambiar_estado_turno(id_, "confirmado", ANTONELA)
        with self.assertRaises(AlmacenError):
            self.almacen.cambiar_estado_turno(id_, "movido", ANTONELA)   # falta la nueva hora
        self.almacen.cambiar_estado_turno(id_, "movido", ANTONELA, nuevo_inicio="2099-01-02T12:00")
        t = self.almacen.turno(id_)
        self.assertEqual((t["estado"], t["sena"], t["inicio"]), ("movido", "recibida", "2099-01-02T12:00"))

    def test_estado_invalido_se_rechaza(self):
        id_ = self.turno_de_prueba()
        with self.assertRaises(AlmacenError):
            self.almacen.cambiar_estado_turno(id_, "borrado", ANTONELA)

    def test_supabase_avisa_que_falta(self):
        with self.assertRaises(AlmacenError):
            crear_almacen({"storage": {"provider": "supabase"}})


class TestAprobaciones(Base):
    def test_pedir_queda_esperando(self):
        id_ = self.cola.pedir("recepcionista", "Hola, te paso la info")
        self.assertEqual(self.cola.cuantas_esperando(), 1)
        self.assertIsNone(self.cola.texto_aprobado(id_))

    def test_borrador_vacio_se_rechaza(self):
        with self.assertRaises(AlmacenError):
            self.cola.pedir("recepcionista", "   ")

    def test_agente_no_puede_aprobar_ni_descartar(self):
        id_ = self.cola.pedir("recepcionista", "Hola")
        with self.assertRaises(PermisoDenegado):
            self.cola.aprobar(id_, "recepcionista")
        with self.assertRaises(PermisoDenegado):
            self.cola.descartar(id_, "orquestador")
        self.assertEqual(self.cola.cuantas_esperando(), 1)

    def test_antonela_aprueba_tal_cual(self):
        id_ = self.cola.pedir("recepcionista", "Hola")
        self.cola.aprobar(id_, ANTONELA)
        self.assertEqual(self.cola.texto_aprobado(id_), "Hola")
        self.assertEqual(self.cola.cuantas_esperando(), 0)

    def test_antonela_aprueba_corregido(self):
        id_ = self.cola.pedir("recepcionista", "Hola")
        self.cola.aprobar(id_, ANTONELA, texto_final="Hola, linda")
        self.assertEqual(self.cola.texto_aprobado(id_), "Hola, linda")

    def test_descartado_no_sale(self):
        id_ = self.cola.pedir("recepcionista", "Hola")
        self.cola.descartar(id_, ANTONELA)
        self.assertIsNone(self.cola.texto_aprobado(id_))

    def test_decision_no_se_cambia(self):
        id_ = self.cola.pedir("recepcionista", "Hola")
        self.cola.descartar(id_, ANTONELA)
        with self.assertRaises(YaDecidida):
            self.cola.aprobar(id_, ANTONELA)
        self.assertEqual(self.almacen.aprobacion(id_)["estado"], "descartado")

    def test_actividad_sin_texto_del_mensaje(self):
        id_ = self.cola.pedir("recepcionista", "Hola Laura, tu turno es el martes")
        self.cola.aprobar(id_, ANTONELA)
        for fila in self.almacen.actividad():
            self.assertNotIn("Laura", " ".join(fila.values()))


class TestOrquestador(Base):
    def test_deriva_turnos_a_agenda(self):
        agente, resp = self.orq.atender("¿Qué turnos tengo mañana?")
        self.assertEqual(agente, "agenda")
        self.assertIn("todavía no está armado", resp)

    def test_deriva_consulta_a_recepcionista(self):
        agente, _ = self.orq.atender("Contestale a la chica que preguntó cuánto sale masajes")
        self.assertEqual(agente, "recepcionista")

    def test_deriva_contactos_a_datos(self):
        agente, _ = self.orq.atender("Importá los contactos del celu")
        self.assertEqual(agente, "datos")

    def test_deriva_quien_no_confirmo_a_recordatorios(self):
        agente, _ = self.orq.atender("¿Quién no confirmó?")
        self.assertEqual(agente, "recordatorios")

    def test_deriva_instagram_a_contenido(self):
        agente, _ = self.orq.atender("Necesito ideas para un reel de Instagram")
        self.assertEqual(agente, "contenido")

    def test_no_pasa_a_nadie_confirmar_o_cancelar_turnos(self):
        for pedido in ("Confirmá el turno de mañana", "Cancelá el turno de las 11",
                       "Marcá la seña como recibida"):
            agente, resp = self.orq.atender(pedido)
            self.assertEqual(agente, NO_LO_HACE, pedido)
            self.assertIn("solo vos", resp)

    def test_no_toca_plata_ni_borra(self):
        self.assertIn("no toca plata", self.orq.atender("Cobrale la seña")[1])
        self.assertIn("no se borra nada", self.orq.atender("Borrá esa clienta")[1])

    def test_reporte_lo_hace_el_orquestador(self):
        agente, resp = self.orq.atender("Pasame el reporte")
        self.assertEqual(agente, REPORTE)
        self.assertIn("No hay mensajes esperando tu OK", resp)
        self.assertIn("Mañana no tenés turnos", resp)

    def test_no_entiende_pregunta(self):
        agente, resp = self.orq.atender("hola")
        self.assertIsNone(agente)
        self.assertIn("No me quedó claro", resp)

    def test_vacio(self):
        agente, resp = self.orq.atender("   ")
        self.assertIsNone(agente)
        self.assertIn("No me escribiste nada", resp)

    def test_actividad_sin_texto_del_pedido(self):
        self.orq.atender("Contestale a Laura Gómez al 280 400 0001")
        for fila in self.almacen.actividad():
            linea = " ".join(fila.values())
            self.assertNotIn("Laura", linea)
            self.assertNotIn("0001", linea)

    def test_reporte_con_datos(self):
        self.cola.pedir("recepcionista", "borrador 1")
        self.cola.pedir("recepcionista", "borrador 2")
        self.almacen.registrar_actividad("recepcionista", "recibió una consulta")
        confirmo = self.turno_de_prueba("Ana", "2804000001")
        self.turno_de_prueba("Bea", "2804000002")
        self.almacen.marcar_confirmo_clienta(confirmo)
        cancelado = self.turno_de_prueba("Cata", "2804000003")
        self.almacen.cambiar_estado_turno(cancelado, "cancelado", ANTONELA)
        resp = self.orq.armar_reporte()
        self.assertIn("Mensajes esperando tu OK: 2", resp)
        self.assertIn("Consultas de hoy: 1", resp)
        self.assertIn("Mañana tenés 2 turnos", resp)
        self.assertIn("Todavía no confirmaron: Bea", resp)
        self.assertNotIn("Ana", resp)
        self.assertNotIn("Cata", resp)
        self.assertNotIn("2804", resp)
        self.assertIn("Señas que faltan: 2", resp)

    def test_reporte_cuenta_pedidos_de_hoy(self):
        self.orq.atender("Necesito un reel")
        self.orq.atender("hola")
        self.assertIn("Pedidos que me hiciste hoy: 2", self.orq.armar_reporte())

    def test_habla_de_vos_y_sin_prometer_envios(self):
        textos = " ".join(list(self.orq.mensajes.values()) + list(self.orq.textos_reporte.values())).lower()
        for palabra in ("usted", "tienes", "quieres", "envié", "mandé", "confirmé", "cobré"):
            self.assertNotIn(palabra, textos)


if __name__ == "__main__":
    unittest.main()
