# -*- coding: utf-8 -*-
import io
import json
import sys
import threading
import unittest
from http.client import HTTPConnection
from http.server import ThreadingHTTPServer
from pathlib import Path
from unittest.mock import patch

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))

import app  # noqa: E402
from runner import ejecutar_auditoria  # noqa: E402

CRITERIOS = REPO / "criterios.md"


def payload_valido():
    return {
        "evidencias": [
            "auditoria determinista con corte MAX_DEPTH=3",
            "validacion estricta de esquema JSON de salida",
        ],
        "requisitos": [
            {
                "tipo": "indispensable",
                "requisito": "Auditoria determinista con corte MAX_DEPTH=3",
                "evidencia": "auditoria determinista con corte MAX_DEPTH=3",
            },
            {
                "tipo": "indispensable",
                "requisito": "Validacion estricta de esquema JSON de salida",
                "evidencia": "validacion estricta de esquema JSON de salida",
            },
        ],
    }


class TestValidarEntrada(unittest.TestCase):
    def test_raiz_no_objeto(self):
        for raiz in (["a"], "texto", 42, None, 3.14):
            with self.subTest(raiz=raiz):
                self.assertIsNotNone(app.validar_entrada(raiz))

    def test_claves_obligatorias_faltantes(self):
        self.assertIsNotNone(app.validar_entrada({"evidencias": []}))
        self.assertIsNotNone(app.validar_entrada({"requisitos": []}))
        self.assertIsNotNone(app.validar_entrada({}))

    def test_evidencias_no_lista_de_str(self):
        for mal in ("texto", 42, [1, 2], [None], {"a": 1}):
            with self.subTest(mal=mal):
                self.assertIsNotNone(
                    app.validar_entrada({"evidencias": mal, "requisitos": []})
                )

    def test_requisitos_no_lista(self):
        self.assertIsNotNone(
            app.validar_entrada({"evidencias": [], "requisitos": "mal"})
        )

    def test_requisito_no_dict(self):
        caso = {"evidencias": [], "requisitos": ["no soy dict"]}
        self.assertIsNotNone(app.validar_entrada(caso))

    def test_campos_con_tipo_incorrecto(self):
        base = {"evidencias": [], "requisitos": [{}]}
        for campo, valor in (
            ("tipo", 1),
            ("requisito", 1),
            ("evidencia", ["x"]),
            ("via_traduccion", "si"),
            ("resaltar_ruido", 1),
        ):
            item = dict(base["requisitos"][0])
            item[campo] = valor
            with self.subTest(campo=campo):
                self.assertIsNotNone(
                    app.validar_entrada({"evidencias": [], "requisitos": [item]})
                )

    def test_claves_desconocidas_raiz_rechazadas(self):
        caso = payload_valido()
        caso["claves_typo"] = True
        self.assertIsNotNone(app.validar_entrada(caso))

    def test_claves_desconocidas_requisito_rechazadas(self):
        caso = payload_valido()
        caso["requisitos"][0]["skill"] = "x"
        self.assertIsNotNone(app.validar_entrada(caso))

    def test_payload_valido_aceptado(self):
        self.assertIsNone(app.validar_entrada(payload_valido()))

    def test_listas_vacias_aceptadas(self):
        self.assertIsNone(app.validar_entrada({"evidencias": [], "requisitos": []}))


class _ServidorMixin:
    @classmethod
    def setUpClass(cls):
        cls.servidor = ThreadingHTTPServer(("127.0.0.1", 0), app.Handler)
        cls.hilo = threading.Thread(target=cls.servidor.serve_forever, daemon=True)
        cls.hilo.start()
        cls.host, cls.puerto = cls.servidor.server_address

    @classmethod
    def tearDownClass(cls):
        cls.servidor.shutdown()
        cls.servidor.server_close()

    def _solicitud(self, metodo, ruta, cuerpo=None, headers=None):
        conn = HTTPConnection(self.host, self.puerto, timeout=10)
        try:
            conn.request(metodo, ruta, body=cuerpo, headers=headers or {})
            resp = conn.getresponse()
            return resp.status, resp.read().decode("utf-8")
        finally:
            conn.close()


class TestIntegracionHTTP(_ServidorMixin, unittest.TestCase):
    def test_200_payload_valido(self):
        cuerpo = json.dumps(payload_valido()).encode("utf-8")
        estado, texto = self._solicitud(
            "POST", "/evaluar", cuerpo, {"Content-Type": "application/json"}
        )
        self.assertEqual(estado, 200)
        datos = json.loads(texto)
        for clave in ("estado", "puntaje_indispensables", "hallazgos_criticos",
                      "costo_pasos", "accion_sugerida"):
            self.assertIn(clave, datos)

    def test_400_json_mal_formado(self):
        estado, texto = self._solicitud(
            "POST", "/evaluar", b"{no soy json",
            {"Content-Type": "application/json"},
        )
        self.assertEqual(estado, 400)
        err = json.loads(texto)["error"]
        self.assertIn("code", err)
        self.assertIn("message", err)

    def test_400_tamano_invalido(self):
        estado, texto = self._solicitud(
            "POST", "/evaluar", b"{}",
            {"Content-Type": "application/json", "Content-Length": "abc"},
        )
        self.assertEqual(estado, 400)
        self.assertIn("code", json.loads(texto)["error"])

    def test_411_sin_content_length(self):
        conn = HTTPConnection(self.host, self.puerto, timeout=10)
        try:
            conn.putrequest("POST", "/evaluar")
            conn.putheader("Content-Type", "application/json")
            conn.endheaders()
            conn.send(b"{}")
            resp = conn.getresponse()
            self.assertEqual(resp.status, 411)
            err = json.loads(resp.read().decode("utf-8"))["error"]
            self.assertIn("code", err)
        finally:
            conn.close()

    def test_413_cuerpo_excesivo(self):
        estado, texto = self._solicitud(
            "POST", "/evaluar", b"{}",
            {"Content-Type": "application/json",
             "Content-Length": str(app.MAX_REQUEST_BYTES + 1)},
        )
        self.assertEqual(estado, 413)
        self.assertIn("code", json.loads(texto)["error"])

    def test_415_content_type_incorrecto(self):
        cuerpo = json.dumps(payload_valido()).encode("utf-8")
        estado, texto = self._solicitud(
            "POST", "/evaluar", cuerpo, {"Content-Type": "text/plain"}
        )
        self.assertEqual(estado, 415)
        self.assertIn("code", json.loads(texto)["error"])

    def test_422_estructura_invalida(self):
        cuerpo = json.dumps({"evidencias": "mal", "requisitos": []}).encode("utf-8")
        estado, texto = self._solicitud(
            "POST", "/evaluar", cuerpo, {"Content-Type": "application/json"}
        )
        self.assertEqual(estado, 422)
        self.assertIn("code", json.loads(texto)["error"])

    def test_422_claves_desconocidas(self):
        caso = payload_valido()
        caso["desconocida"] = 1
        cuerpo = json.dumps(caso).encode("utf-8")
        estado, _ = self._solicitud(
            "POST", "/evaluar", cuerpo, {"Content-Type": "application/json"}
        )
        self.assertEqual(estado, 422)

    def test_404_ruta_inexistente(self):
        estado, texto = self._solicitud("GET", "/no-existe")
        self.assertEqual(estado, 404)
        err = json.loads(texto)["error"]
        self.assertEqual(err["code"], "NOT_FOUND")

    def test_health_sin_invocar_motor(self):
        with patch("app.ejecutar_auditoria") as spy:
            estado, texto = self._solicitud("GET", "/health")
            self.assertEqual(estado, 200)
            self.assertEqual(json.loads(texto)["status"], "ok")
            self.assertEqual(spy.call_count, 0)

    def test_errores_sin_stack_traces_ni_rutas(self):
        pruebas = [
            ("POST", "/evaluar", b"{mal", {"Content-Type": "application/json"}),
            ("GET", "/no-existe", None, {}),
        ]
        for metodo, ruta, cuerpo, headers in pruebas:
            with self.subTest(ruta=ruta):
                _, texto = self._solicitud(metodo, ruta, cuerpo, headers)
                datos = json.loads(texto)
                self.assertIn("error", datos)
                self.assertIsInstance(datos["error"], dict)
                self.assertNotIn("/home/", texto)
                self.assertNotIn("Traceback", texto)


class TestAislamientoMotor(_ServidorMixin, unittest.TestCase):
    def _verificar_no_invocacion(self, metodo, ruta, cuerpo, headers):
        with patch("app.ejecutar_auditoria") as spy:
            estado, _ = self._solicitud(metodo, ruta, cuerpo, headers)
            self.assertNotEqual(estado, 200)
            self.assertEqual(spy.call_count, 0)

    def test_motor_aislado_en_fallos_http(self):
        casos = [
            ("POST", "/evaluar", b"{mal", {"Content-Type": "application/json"}),
            ("POST", "/evaluar", b"{}", {"Content-Type": "text/plain"}),
            ("POST", "/otro", b"{}", {"Content-Type": "application/json"}),
        ]
        for metodo, ruta, cuerpo, headers in casos:
            with self.subTest(ruta=ruta):
                self._verificar_no_invocacion(metodo, ruta, cuerpo, headers)

    def test_motor_aislado_en_validacion_estructural(self):
        caso = {"evidencias": [1, 2], "requisitos": []}
        cuerpo = json.dumps(caso).encode("utf-8")
        self._verificar_no_invocacion(
            "POST", "/evaluar", cuerpo, {"Content-Type": "application/json"}
        )


class TestNoFiltracionLogs(_ServidorMixin, unittest.TestCase):
    DATO_SENSIBLE = "Juan Perez DNI 12.345.678-9 juan.perez@correo.com"

    def test_logs_sin_contenido_sensible(self):
        caso = payload_valido()
        caso["evidencias"].append(self.DATO_SENSIBLE)
        caso["requisitos"].append({
            "tipo": "indispensable",
            "requisito": self.DATO_SENSIBLE,
            "evidencia": self.DATO_SENSIBLE,
        })
        cuerpo = json.dumps(caso).encode("utf-8")
        handler = app.logger.handlers[0]
        stream_original = handler.stream
        buffer = io.StringIO()
        handler.stream = buffer
        try:
            estado, _ = self._solicitud(
                "POST", "/evaluar", cuerpo, {"Content-Type": "application/json"}
            )
            self.assertEqual(estado, 200)
            self._solicitud(
                "POST", "/evaluar", b"{mal",
                {"Content-Type": "application/json"},
            )
        finally:
            handler.stream = stream_original
        logs = buffer.getvalue()
        self.assertIn("request_id=", logs)
        self.assertNotIn("Juan Perez", logs)
        self.assertNotIn("12.345.678-9", logs)
        self.assertNotIn("juan.perez@correo.com", logs)


class TestRegresionMotor(unittest.TestCase):
    def test_caso_3_3_aprobado(self):
        caso = {
            "evidencias": [
                "auditoria determinista con corte MAX_DEPTH=3",
                "validacion estricta de esquema JSON de salida",
                "bitacora determinista de salida",
            ],
            "requisitos": [
                {"tipo": "indispensable",
                 "requisito": "Auditoria determinista con corte MAX_DEPTH=3",
                 "evidencia": "auditoria determinista con corte MAX_DEPTH=3"},
                {"tipo": "indispensable",
                 "requisito": "Validacion estricta de esquema JSON de salida",
                 "evidencia": "validacion estricta de esquema JSON de salida"},
                {"tipo": "indispensable",
                 "requisito": "Bitacora determinista de salida",
                 "evidencia": "bitacora determinista de salida"},
            ],
        }
        reporte = ejecutar_auditoria(caso, CRITERIOS)
        self.assertEqual(reporte["estado"], "APROBADO")
        self.assertEqual(reporte["puntaje_indispensables"], "3/3")
        self.assertEqual(reporte["hallazgos_criticos"], [])
        self.assertEqual(reporte["costo_pasos"], 3)

    def test_caso_2_3_requiere_hitl(self):
        caso = {
            "evidencias": [
                "auditoria determinista con corte MAX_DEPTH=3",
                "validacion estricta de esquema JSON de salida",
            ],
            "requisitos": [
                {"tipo": "indispensable",
                 "requisito": "Auditoria determinista con corte MAX_DEPTH=3",
                 "evidencia": "auditoria determinista con corte MAX_DEPTH=3"},
                {"tipo": "indispensable",
                 "requisito": "Validacion estricta de esquema JSON de salida",
                 "evidencia": "validacion estricta de esquema JSON de salida"},
                {"tipo": "indispensable",
                 "requisito": "Implementacion de servidor MCP",
                 "evidencia": ""},
            ],
        }
        reporte = ejecutar_auditoria(caso, CRITERIOS)
        self.assertEqual(reporte["estado"], "REQUIERE_HITL")
        self.assertEqual(reporte["puntaje_indispensables"], "2/3")
        self.assertTrue(
            any("MCP" in h or "Brecha" in h for h in reporte["hallazgos_criticos"])
        )

    def test_caso_ind_trad_mantiene_hitl(self):
        caso = {
            "evidencias": ["orquestacion modular de skills / flujos con validacion"],
            "requisitos": [
                {"tipo": "indispensable",
                 "requisito": "Workflow orchestration",
                 "evidencia": "orquestacion modular de skills / flujos con validacion"}
            ],
        }
        reporte = ejecutar_auditoria(caso, CRITERIOS)
        self.assertEqual(reporte["estado"], "REQUIERE_HITL")
        self.assertNotEqual(reporte["estado"], "APROBADO")
        self.assertEqual(reporte["puntaje_indispensables"], "0.8/1")

    def test_equivalencia_prohibida_mcp_sin_evidencia_directa(self):
        caso = {
            "evidencias": ["orquestacion modular de skills / flujos con validacion"],
            "requisitos": [
                {"tipo": "indispensable", "requisito": "MCP",
                 "evidencia": "orquestacion de skills con validacion"}
            ],
        }
        reporte = ejecutar_auditoria(caso, CRITERIOS)
        self.assertEqual(reporte["estado"], "FALLO_RUIDO")
        self.assertEqual(reporte["puntaje_indispensables"], "0/1")

    def test_log_excluye_query_string_en_ruta(self):
        import io
        import json
        import threading
        from http.server import ThreadingHTTPServer
        from urllib.request import urlopen
        import app as n3n_app

        buf = io.StringIO()
        server = ThreadingHTTPServer(("127.0.0.1", 0), n3n_app.Handler)
        port = server.server_address[1]
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        handler = n3n_app.logger.handlers[0] if n3n_app.logger.handlers else None
        orig_stream = handler.stream if handler else None
        try:
            if handler is not None:
                handler.stream = buf
            with urlopen(f"http://127.0.0.1:{port}/health?token=secreto", timeout=3) as resp:
                self.assertEqual(resp.status, 200)
                payload = json.loads(resp.read().decode("utf-8"))
                self.assertIn("status", payload)
        finally:
            if handler is not None and orig_stream is not None:
                handler.stream = orig_stream
            server.shutdown()
            server.server_close()

        logs = buf.getvalue()
        self.assertIn("/health", logs)
        self.assertNotIn("token", logs)
        self.assertNotIn("secreto", logs)

    def test_post_evaluar_excluye_query_string_en_log(self):
        import io
        import json
        import threading
        from http.server import ThreadingHTTPServer
        from urllib.error import HTTPError
        from urllib.request import Request, urlopen
        import app as n3n_app

        buf = io.StringIO()
        server = ThreadingHTTPServer(("127.0.0.1", 0), n3n_app.Handler)
        port = server.server_address[1]
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        handler = n3n_app.logger.handlers[0] if n3n_app.logger.handlers else None
        orig_stream = handler.stream if handler else None
        payload = json.dumps({
            "evidencias": ["orquestacion modular de skills / flujos con validacion"],
            "requisitos": [
                {
                    "tipo": "indispensable",
                    "requisito": "Workflow orchestration",
                    "evidencia": "orquestacion modular de skills / flujos con validacion",
                }
            ],
        }).encode("utf-8")
        try:
            if handler is not None:
                handler.stream = buf
            req = Request(
                f"http://127.0.0.1:{port}/evaluar?token=secreto",
                data=payload,
                headers={"Content-Type": "application/json; charset=utf-8"},
                method="POST",
            )
            try:
                with urlopen(req, timeout=3) as resp:
                    self.assertEqual(resp.status, 200)
            except HTTPError as err:
                self.assertIn(err.code, (200, 400, 422))
        finally:
            if handler is not None and orig_stream is not None:
                handler.stream = orig_stream
            server.shutdown()
            server.server_close()

        logs = buf.getvalue()
        self.assertIn("/evaluar", logs)
        self.assertNotIn("token", logs)
        self.assertNotIn("secreto", logs)


if __name__ == "__main__":
    unittest.main()
