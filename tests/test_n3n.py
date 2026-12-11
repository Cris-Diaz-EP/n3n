import io
import json
import logging
import tempfile
import threading
import time
import unittest
from http.client import HTTPConnection
from http.server import ThreadingHTTPServer
from pathlib import Path
from unittest.mock import patch

import app
import runner


class TestInputValidation(unittest.TestCase):
    def test_valid_payload_accepted(self):
        payload = {
            "evidencias": ["deterministic audit with MAX_DEPTH=3 cutoff"],
            "requisitos": [
                {
                    "tipo": "indispensable",
                    "requisito": "Deterministic audit with MAX_DEPTH=3 cutoff",
                    "evidencia": "deterministic audit with MAX_DEPTH=3 cutoff",
                    "via_traduccion": False,
                    "resaltar_ruido": False,
                }
            ],
        }
        self.assertIsNone(app.validar_entrada(payload))

    def test_empty_lists_accepted(self):
        payload = {"evidencias": [], "requisitos": []}
        self.assertIsNone(app.validar_entrada(payload))

    def test_root_not_object(self):
        for bad in ([], "string", 123, None, True):
            with self.subTest(bad=bad):
                err = app.validar_entrada(bad)
                self.assertIsNotNone(err)

    def test_missing_required_keys(self):
        for bad in ({}, {"evidencias": []}, {"requisitos": []}):
            with self.subTest(bad=bad):
                err = app.validar_entrada(bad)
                self.assertIsNotNone(err)

    def test_unknown_root_keys_rejected(self):
        payload = {"evidencias": [], "requisitos": [], "extra_root": 1}
        err = app.validar_entrada(payload)
        self.assertIsNotNone(err)
        self.assertIn("fail-closed", err.lower())

    def test_evidencias_not_list_of_str(self):
        for bad in ("not-a-list", 123, ["ok", 456], [None]):
            with self.subTest(bad=bad):
                err = app.validar_entrada({"evidencias": bad, "requisitos": []})
                self.assertIsNotNone(err)

    def test_requisitos_not_list(self):
        for bad in ("not-a-list", {}, 123, None):
            with self.subTest(bad=bad):
                err = app.validar_entrada({"evidencias": [], "requisitos": bad})
                self.assertIsNotNone(err)

    def test_requirement_not_dict(self):
        for bad in (["item"], [123], [None]):
            with self.subTest(bad=bad):
                err = app.validar_entrada({"evidencias": [], "requisitos": bad})
                self.assertIsNotNone(err)

    def test_unknown_requirement_keys_rejected(self):
        payload = {
            "evidencias": [],
            "requisitos": [{"requisito": "X", "unknown_field": True}],
        }
        err = app.validar_entrada(payload)
        self.assertIsNotNone(err)
        self.assertIn("fail-closed", err.lower())

    def test_fields_with_wrong_type(self):
        cases = [
            {"requisito": 123},
            {"tipo": 99},
            {"tipo": "invalid_type"},
            {"evidencia": ["not-str"]},
            {"via_traduccion": "true"},
            {"resaltar_ruido": 1},
        ]
        for req in cases:
            with self.subTest(req=req):
                err = app.validar_entrada({"evidencias": [], "requisitos": [req]})
                self.assertIsNotNone(err)


class TestEngineRegression(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.criterios_path = Path(self.tmp.name) / "criteria.md"
        self.criterios_path.write_text("# Criteria\nMAX_DEPTH = 3\n", encoding="utf-8")

    def tearDown(self):
        self.tmp.cleanup()

    def test_case_3_of_3_approved(self):
        caso = {
            "evidencias": [
                "deterministic audit with MAX_DEPTH=3 cutoff",
                "strict JSON output schema validation",
                "fail-closed execution and HITL gates",
            ],
            "requisitos": [
                {
                    "tipo": "indispensable",
                    "requisito": "Deterministic audit with MAX_DEPTH=3 cutoff",
                    "evidencia": "deterministic audit with MAX_DEPTH=3 cutoff",
                },
                {
                    "tipo": "indispensable",
                    "requisito": "Strict JSON output schema validation",
                    "evidencia": "strict JSON output schema validation",
                },
                {
                    "tipo": "indispensable",
                    "requisito": "Fail-closed execution and HITL gates",
                    "evidencia": "fail-closed execution and HITL gates",
                },
            ],
        }
        res = runner.ejecutar_auditoria(caso, self.criterios_path)
        self.assertEqual(res["estado"], "APROBADO")
        self.assertEqual(res["puntaje_indispensables"], "3/3")
        self.assertEqual(res["hallazgos_criticos"], [])
        self.assertLessEqual(res["costo_pasos"], runner.MAX_DEPTH)

    def test_case_2_of_3_requires_hitl(self):
        caso = {
            "evidencias": [
                "deterministic audit with MAX_DEPTH=3 cutoff",
                "strict JSON output schema validation",
            ],
            "requisitos": [
                {
                    "tipo": "indispensable",
                    "requisito": "Deterministic audit with MAX_DEPTH=3 cutoff",
                    "evidencia": "deterministic audit with MAX_DEPTH=3 cutoff",
                },
                {
                    "tipo": "indispensable",
                    "requisito": "Strict JSON output schema validation",
                    "evidencia": "strict JSON output schema validation",
                },
                {
                    "tipo": "indispensable",
                    "requisito": "MCP server implementation",
                    "evidencia": "",
                },
            ],
        }
        res = runner.ejecutar_auditoria(caso, self.criterios_path)
        self.assertEqual(res["estado"], "REQUIERE_HITL")
        self.assertEqual(res["puntaje_indispensables"], "2/3")
        self.assertEqual(len(res["hallazgos_criticos"]), 1)
        self.assertLessEqual(res["costo_pasos"], runner.MAX_DEPTH)

    def test_ind_trad_keeps_hitl(self):
        caso = {
            "evidencias": ["workflow orchestration"],
            "requisitos": [
                {
                    "tipo": "indispensable",
                    "requisito": "Workflow orchestration",
                    "evidencia": "workflow orchestration",
                    "via_traduccion": True,
                }
            ],
        }
        res = runner.ejecutar_auditoria(caso, self.criterios_path)
        self.assertEqual(res["estado"], "REQUIERE_HITL")
        self.assertEqual(res["puntaje_indispensables"], "0.8/1")
        self.assertLessEqual(res["costo_pasos"], runner.MAX_DEPTH)

    def test_prohibited_equivalence_mcp_without_direct_evidence(self):
        caso = {
            "evidencias": ["mcp"],
            "requisitos": [
                {
                    "tipo": "indispensable",
                    "requisito": "MCP",
                    "evidencia": "mcp",
                }
            ],
        }
        res = runner.ejecutar_auditoria(caso, self.criterios_path)
        self.assertEqual(res["estado"], "FALLO_RUIDO")
        self.assertEqual(res["puntaje_indispensables"], "0/1")
        self.assertLessEqual(res["costo_pasos"], runner.MAX_DEPTH)

    def test_log_excludes_query_string_in_path(self):
        stream = io.StringIO()
        handler = logging.StreamHandler(stream)
        handler.setFormatter(logging.Formatter("%(message)s"))
        app.logger.addHandler(handler)
        prev_level = app.logger.level
        app.logger.setLevel(logging.INFO)
        try:
            srv = app.ThreadingHTTPServer(("127.0.0.1", 0), app.Handler)
            port = srv.server_address[1]
            t = threading.Thread(target=srv.serve_forever, daemon=True)
            t.start()
            try:
                conn = HTTPConnection("127.0.0.1", port, timeout=5)
                conn.request("GET", "/health?secret_token=xyz123")
                resp = conn.getresponse()
                resp.read()
                conn.close()
            finally:
                srv.shutdown()
                t.join(timeout=2)
                srv.server_close()
        finally:
            handler.flush()
            app.logger.removeHandler(handler)
            app.logger.setLevel(prev_level)

        logs = stream.getvalue()
        self.assertIn("ruta=/health", logs)
        self.assertNotIn("secret_token", logs)
        self.assertNotIn("xyz123", logs)

    def test_post_evaluate_excludes_query_string_in_log(self):
        stream = io.StringIO()
        handler = logging.StreamHandler(stream)
        handler.setFormatter(logging.Formatter("%(message)s"))
        app.logger.addHandler(handler)
        prev_level = app.logger.level
        app.logger.setLevel(logging.INFO)
        try:
            srv = app.ThreadingHTTPServer(("127.0.0.1", 0), app.Handler)
            port = srv.server_address[1]
            t = threading.Thread(target=srv.serve_forever, daemon=True)
            t.start()
            try:
                body = json.dumps({"evidencias": [], "requisitos": []}).encode("utf-8")
                conn = HTTPConnection("127.0.0.1", port, timeout=5)
                conn.request(
                    "POST",
                    "/evaluar?api_key=leaked_value",
                    body=body,
                    headers={
                        "Content-Type": "application/json",
                        "Content-Length": str(len(body)),
                    },
                )
                resp = conn.getresponse()
                resp.read()
                conn.close()
            finally:
                srv.shutdown()
                srv.server_close()
        finally:
            app.logger.removeHandler(handler)
            app.logger.setLevel(prev_level)

        logs = stream.getvalue()
        self.assertIn("ruta=/evaluar", logs)
        self.assertNotIn("api_key", logs)
        self.assertNotIn("leaked_value", logs)


class TestHttpIntegration(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.server = ThreadingHTTPServer(("127.0.0.1", 0), app.Handler)
        cls.port = cls.server.server_address[1]
        cls.thread = threading.Thread(target=cls.server.serve_forever, daemon=True)
        cls.thread.start()
        time.sleep(0.05)

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.server.server_close()
        cls.thread.join(timeout=2)

    def _request(self, method, path, body=None, headers=None):
        conn = HTTPConnection("127.0.0.1", self.port, timeout=5)
        try:
            conn.request(method, path, body=body, headers=headers or {})
            resp = conn.getresponse()
            raw = resp.read()
            return resp.status, dict(resp.getheaders()), raw
        finally:
            conn.close()

    def test_200_valid_payload(self):
        payload = json.dumps({
            "evidencias": ["deterministic audit with MAX_DEPTH=3 cutoff"],
            "requisitos": [
                {
                    "tipo": "indispensable",
                    "requisito": "Deterministic audit with MAX_DEPTH=3 cutoff",
                    "evidencia": "deterministic audit with MAX_DEPTH=3 cutoff",
                }
            ],
        }).encode("utf-8")
        status, _, raw = self._request(
            "POST",
            "/evaluar",
            body=payload,
            headers={"Content-Type": "application/json", "Content-Length": str(len(payload))},
        )
        self.assertEqual(status, 200)
        data = json.loads(raw.decode("utf-8"))
        self.assertEqual(data["estado"], "APROBADO")

    def test_400_malformed_json(self):
        body = b"{invalid json"
        status, _, raw = self._request(
            "POST",
            "/evaluar",
            body=body,
            headers={"Content-Type": "application/json", "Content-Length": str(len(body))},
        )
        self.assertEqual(status, 400)
        err = json.loads(raw.decode("utf-8"))["error"]
        self.assertEqual(err["code"], "BAD_REQUEST")

    def test_400_invalid_size(self):
        body = b"{}"
        status, _, raw = self._request(
            "POST",
            "/evaluar",
            body=body,
            headers={"Content-Type": "application/json", "Content-Length": "abc"},
        )
        self.assertEqual(status, 400)
        err = json.loads(raw.decode("utf-8"))["error"]
        self.assertEqual(err["code"], "BAD_REQUEST")

    def test_404_missing_route(self):
        status, _, raw = self._request("GET", "/no-existe")
        self.assertEqual(status, 404)
        err = json.loads(raw.decode("utf-8"))["error"]
        self.assertEqual(err["code"], "NOT_FOUND")

    def test_411_missing_content_length(self):
        import socket
        with socket.create_connection(("127.0.0.1", self.port), timeout=5) as sock:
            req = (
                "POST /evaluar HTTP/1.1\r\n"
                "Host: 127.0.0.1\r\n"
                "Content-Type: application/json\r\n"
                "Connection: close\r\n\r\n{}"
            ).encode("utf-8")
            sock.sendall(req)
            resp_bytes = b""
            while True:
                chunk = sock.recv(4096)
                if not chunk:
                    break
                resp_bytes += chunk
        header_part, _, body_part = resp_bytes.partition(b"\r\n\r\n")
        status_line = header_part.splitlines()[0].decode("iso-8859-1")
        status = int(status_line.split()[1])
        self.assertEqual(status, 411)
        err = json.loads(body_part.decode("utf-8"))["error"]
        self.assertEqual(err["code"], "LENGTH_REQUIRED")

    def test_413_payload_too_large(self):
        oversized = b"x" * (app.MAX_REQUEST_BYTES + 1)
        try:
            status, _, raw = self._request(
                "POST",
                "/evaluar",
                body=oversized,
                headers={"Content-Type": "application/json", "Content-Length": str(len(oversized))},
            )
        except (BrokenPipeError, ConnectionAbortedError, ConnectionResetError):
            self.assertGreater(len(oversized), app.MAX_REQUEST_BYTES)
            return
        self.assertEqual(status, 413)
        err = json.loads(raw.decode("utf-8"))["error"]
        self.assertEqual(err["code"], "PAYLOAD_TOO_LARGE")

    def test_415_wrong_content_type(self):
        body = b"{}"
        status, _, raw = self._request(
            "POST",
            "/evaluar",
            body=body,
            headers={"Content-Type": "text/plain", "Content-Length": str(len(body))},
        )
        self.assertEqual(status, 415)
        err = json.loads(raw.decode("utf-8"))["error"]
        self.assertEqual(err["code"], "UNSUPPORTED_MEDIA_TYPE")

    def test_422_unknown_keys(self):
        body = json.dumps({"evidencias": [], "requisitos": [], "rogue": 1}).encode("utf-8")
        status, _, raw = self._request(
            "POST",
            "/evaluar",
            body=body,
            headers={"Content-Type": "application/json", "Content-Length": str(len(body))},
        )
        self.assertEqual(status, 422)
        err = json.loads(raw.decode("utf-8"))["error"]
        self.assertEqual(err["code"], "UNPROCESSABLE_ENTITY")

    def test_422_invalid_structure(self):
        body = json.dumps({"evidencias": "not-list", "requisitos": []}).encode("utf-8")
        status, _, raw = self._request(
            "POST",
            "/evaluar",
            body=body,
            headers={"Content-Type": "application/json", "Content-Length": str(len(body))},
        )
        self.assertEqual(status, 422)
        err = json.loads(raw.decode("utf-8"))["error"]
        self.assertEqual(err["code"], "UNPROCESSABLE_ENTITY")

    def test_errors_without_stack_traces_or_paths(self):
        status, _, raw = self._request(
            "POST",
            "/evaluar",
            body=b"{bad",
            headers={"Content-Type": "application/json", "Content-Length": "4"},
        )
        self.assertEqual(status, 400)
        text = raw.decode("utf-8")
        self.assertNotIn("Traceback", text)
        self.assertNotIn("C:\\", text)
        self.assertNotIn("/Users/", text)

    def test_health_without_invoking_engine(self):
        with patch.object(app, "ejecutar_auditoria", side_effect=AssertionError("Should not run")):
            status, _, raw = self._request("GET", "/health")
        self.assertEqual(status, 200)
        data = json.loads(raw.decode("utf-8"))
        self.assertEqual(data.get("status"), "ok")


class TestEngineIsolation(unittest.TestCase):
    def test_engine_isolated_on_http_failures(self):
        with patch.object(app, "ejecutar_auditoria", side_effect=AssertionError("Should not run")):
            srv = ThreadingHTTPServer(("127.0.0.1", 0), app.Handler)
            port = srv.server_address[1]
            t = threading.Thread(target=srv.serve_forever, daemon=True)
            t.start()
            try:
                conn = HTTPConnection("127.0.0.1", port, timeout=5)
                conn.request("POST", "/evaluar", body=b"{bad", headers={"Content-Type": "application/json", "Content-Length": "4"})
                r1 = conn.getresponse()
                r1.read()
                self.assertEqual(r1.status, 400)

                conn.request("POST", "/evaluar", body=b"{}", headers={"Content-Type": "text/plain", "Content-Length": "2"})
                r2 = conn.getresponse()
                r2.read()
                self.assertEqual(r2.status, 415)

                conn.request("GET", "/other")
                r3 = conn.getresponse()
                r3.read()
                self.assertEqual(r3.status, 404)
                conn.close()
            finally:
                srv.shutdown()
                srv.server_close()

    def test_engine_isolated_on_structural_validation(self):
        with patch.object(app, "ejecutar_auditoria", side_effect=AssertionError("Should not run")):
            srv = ThreadingHTTPServer(("127.0.0.1", 0), app.Handler)
            port = srv.server_address[1]
            t = threading.Thread(target=srv.serve_forever, daemon=True)
            t.start()
            try:
                body = json.dumps({"evidencias": [], "requisitos": [], "extra": 1}).encode("utf-8")
                conn = HTTPConnection("127.0.0.1", port, timeout=5)
                conn.request("POST", "/evaluar", body=body, headers={"Content-Type": "application/json", "Content-Length": str(len(body))})
                r = conn.getresponse()
                r.read()
                self.assertEqual(r.status, 422)
                conn.close()
            finally:
                srv.shutdown()
                srv.server_close()


class TestSafeLogging(unittest.TestCase):
    def test_logs_without_sensitive_content(self):
        stream = io.StringIO()
        handler = logging.StreamHandler(stream)
        handler.setFormatter(logging.Formatter("%(message)s"))
        app.logger.addHandler(handler)
        prev_level = app.logger.level
        app.logger.setLevel(logging.INFO)
        try:
            srv = ThreadingHTTPServer(("127.0.0.1", 0), app.Handler)
            port = srv.server_address[1]
            t = threading.Thread(target=srv.serve_forever, daemon=True)
            t.start()
            try:
                secret_marker = "CONFIDENTIAL_SECRET_PAYLOAD_999"
                body = json.dumps({
                    "evidencias": [secret_marker],
                    "requisitos": [{"requisito": secret_marker, "evidencia": secret_marker}],
                }).encode("utf-8")
                conn = HTTPConnection("127.0.0.1", port, timeout=5)
                conn.request("POST", "/evaluar", body=body, headers={"Content-Type": "application/json", "Content-Length": str(len(body))})
                resp = conn.getresponse()
                resp.read()
                conn.close()
            finally:
                srv.shutdown()
                srv.server_close()
        finally:
            app.logger.removeHandler(handler)
            app.logger.setLevel(prev_level)

        self.assertNotIn("CONFIDENTIAL_SECRET_PAYLOAD_999", stream.getvalue())


if __name__ == "__main__":
    unittest.main()

