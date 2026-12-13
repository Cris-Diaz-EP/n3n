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
from unittest import case
from unittest.mock import patch

import app
import runner


class TestInputValidation(unittest.TestCase):
    def test_valid_payload_accepted(self):
        payload = {
            "evidence": ["deterministic audit with MAX_DEPTH=3 cutoff"],
            "requirements": [
                {
                    "type": "indispensable",
                    "requirement": "Deterministic audit with MAX_DEPTH=3 cutoff",
                    "evidence": "deterministic audit with MAX_DEPTH=3 cutoff",
                    "via_translation": False,
                    "highlight_noise": False,
                }
            ],
        }
        self.assertIsNone(app.validate_input(payload))

    def test_empty_lists_accepted(self):
        payload = {"evidence": [], "requirements": []}
        self.assertIsNone(app.validate_input(payload))

    def test_root_not_object(self):
        for bad in ([], "string", 123, None, True):
            with self.subTest(bad=bad):
                err = app.validate_input(bad)
                self.assertIsNotNone(err)

    def test_missing_required_keys(self):
        for bad in ({}, {"evidence": []}, {"requirements": []}):
            with self.subTest(bad=bad):
                err = app.validate_input(bad)
                self.assertIsNotNone(err)

    def test_unknown_root_keys_rejected(self):
        payload = {"evidence": [], "requirements": [], "extra_root": 1}
        err = app.validate_input(payload)
        self.assertIsNotNone(err)
        self.assertIn("fail-closed", err.lower())

    def test_evidence_not_list_of_str(self):
        for bad in ("not-a-list", 123, ["ok", 456], [None]):
            with self.subTest(bad=bad):
                err = app.validate_input({"evidence": bad, "requirements": []})
                self.assertIsNotNone(err)

    def test_requirements_not_list(self):
        for bad in ("not-a-list", {}, 123, None):
            with self.subTest(bad=bad):
                err = app.validate_input({"evidence": [], "requirements": bad})
                self.assertIsNotNone(err)

    def test_requirement_not_dict(self):
        for bad in (["item"], [123], [None]):
            with self.subTest(bad=bad):
                err = app.validate_input({"evidence": [], "requirements": bad})
                self.assertIsNotNone(err)

    def test_unknown_requirement_keys_rejected(self):
        payload = {
            "evidence": [],
            "requirements": [{"requirement": "X", "unknown_field": True}],
        }
        err = app.validate_input(payload)
        self.assertIsNotNone(err)
        self.assertIn("fail-closed", err.lower())

    def test_fields_with_wrong_type(self):
        cases = [
            {"requirement": 123},
            {"type": 99},
            {"type": "invalid_type"},
            {"evidence": ["not-str"]},
            {"via_translation": "true"},
            {"highlight_noise": 1},
        ]
        for req in cases:
            with self.subTest(req=req):
                err = app.validate_input({"evidence": [], "requirements": [req]})
                self.assertIsNotNone(err)


class TestEngineRegression(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.criteria_path = Path(self.tmp.name) / "criteria.md"
        self.criteria_path.write_text("# Criteria\nMAX_DEPTH = 3\n", encoding="utf-8")

    def tearDown(self):
        self.tmp.cleanup()

    def test_case_3_of_3_approved(self):
        case = {
            "evidence": [
                "deterministic audit with MAX_DEPTH=3 cutoff",
                "strict JSON output schema validation",
                "fail-closed execution and HITL gates",
            ],
            "requirements": [
                {
                    "type": "indispensable",
                    "requirement": "Deterministic audit with MAX_DEPTH=3 cutoff",
                    "evidence": "deterministic audit with MAX_DEPTH=3 cutoff",
                },
                {
                    "type": "indispensable",
                    "requirement": "Strict JSON output schema validation",
                    "evidence": "strict JSON output schema validation",
                },
                {
                    "type": "indispensable",
                    "requirement": "Fail-closed execution and HITL gates",
                    "evidence": "fail-closed execution and HITL gates",
                },
            ],
        }
        res = runner.run_audit(case, self.criteria_path)
        self.assertEqual(res["status"], "APPROVED")
        self.assertEqual(res["indispensable_score"], "3/3")
        self.assertEqual(res["critical_findings"], [])
        self.assertLessEqual(res["step_cost"], runner.MAX_DEPTH)

    def test_case_2_of_3_requires_hitl(self):
        case = {
            "evidence": [
                "deterministic audit with MAX_DEPTH=3 cutoff",
                "strict JSON output schema validation",
            ],
            "requirements": [
                {
                    "type": "indispensable",
                    "requirement": "Deterministic audit with MAX_DEPTH=3 cutoff",
                    "evidence": "deterministic audit with MAX_DEPTH=3 cutoff",
                },
                {
                    "type": "indispensable",
                    "requirement": "Strict JSON output schema validation",
                    "evidence": "strict JSON output schema validation",
                },
                {
                    "type": "indispensable",
                    "requirement": "MCP server implementation",
                    "evidence": "",
                },
            ],
        }
        res = runner.run_audit(case, self.criteria_path)
        self.assertEqual(res["status"], "REQUIRES_HITL")
        self.assertEqual(res["indispensable_score"], "2/3")
        self.assertEqual(len(res["critical_findings"]), 1)
        self.assertLessEqual(res["step_cost"], runner.MAX_DEPTH)

    def test_ind_trad_keeps_hitl(self):
        case = {
            "evidence": ["workflow orchestration"],
            "requirements": [
                {
                    "type": "indispensable",
                    "requirement": "Workflow orchestration",
                    "evidence": "workflow orchestration",
                    "via_translation": True,
                }
            ],
        }
        res = runner.run_audit(case, self.criteria_path)
        self.assertEqual(res["status"], "REQUIRES_HITL")
        self.assertEqual(res["indispensable_score"], "0.8/1")
        self.assertLessEqual(res["step_cost"], runner.MAX_DEPTH)

    def test_prohibited_equivalence_mcp_without_direct_evidence(self):
        case = {
            "evidence": ["mcp"],
            "requirements": [
                {
                    "type": "indispensable",
                    "requirement": "MCP",
                    "evidence": "mcp",
                }
            ],
        }
        res = runner.run_audit(case, self.criteria_path)
        self.assertEqual(res["status"], "NOISE_FAIL")
        self.assertEqual(res["indispensable_score"], "0/1")
        self.assertLessEqual(res["step_cost"], runner.MAX_DEPTH)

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
        self.assertIn("path=/health", logs)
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
                body = json.dumps({"evidence": [], "requirements": []}).encode("utf-8")
                conn = HTTPConnection("127.0.0.1", port, timeout=5)
                conn.request(
                    "POST",
                    "/evaluate?api_key=leaked_value",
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
        self.assertIn("path=/evaluate", logs)
        self.assertNotIn("api_key", logs)
        self.assertNotIn("leaked_value", logs)



class TestRunnerHardening(unittest.TestCase):
    def setUp(self):
        self.criteria_path = Path(__file__).resolve().parent.parent / "criteria.md"

    def test_run_audit_rejects_invalid_structure(self):
        for bad in (
            {"evidence": [None], "requirements": []},
            {"evidence": [], "requirements": "text"},
            {"evidence": [], "requirements": [], "extra": 1},
        ):
            with self.subTest(bad=bad):
                with self.assertRaises(ValueError):
                    runner.run_audit(bad, self.criteria_path)

    def test_no_indispensable_requirements_requires_hitl(self):
        for requirements in (
            [],
            [{"type": "additional", "requirement": "X", "evidence": "a"}],
        ):
            with self.subTest(requirements=requirements):
                res = runner.run_audit({"evidence": ["a"], "requirements": requirements}, self.criteria_path)
                self.assertEqual(res["status"], "REQUIRES_HITL")
                self.assertEqual(res["indispensable_score"], "0/0")

    def test_cli_invalid_input_exits_cleanly(self):
        import subprocess
        import sys
        with tempfile.TemporaryDirectory() as tmp:
            bad = Path(tmp) / "bad.json"
            bad.write_text('{"evidence": [null], "requirements": []}', encoding="utf-8")
            proc = subprocess.run(
                [sys.executable, str(Path(runner.__file__)), "--case", str(bad), "--criteria", str(self.criteria_path)],
                capture_output=True, text=True,
            )
        self.assertEqual(proc.returncode, 2)
        self.assertIn("n3n error", proc.stderr)
        self.assertNotIn("Traceback", proc.stderr)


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
            "evidence": ["deterministic audit with MAX_DEPTH=3 cutoff"],
            "requirements": [
                {
                    "type": "indispensable",
                    "requirement": "Deterministic audit with MAX_DEPTH=3 cutoff",
                    "evidence": "deterministic audit with MAX_DEPTH=3 cutoff",
                }
            ],
        }).encode("utf-8")
        status, _, raw = self._request(
            "POST",
            "/evaluate",
            body=payload,
            headers={"Content-Type": "application/json", "Content-Length": str(len(payload))},
        )
        self.assertEqual(status, 200)
        data = json.loads(raw.decode("utf-8"))
        self.assertEqual(data["status"], "APPROVED")

    def test_400_malformed_json(self):
        body = b"{invalid json"
        status, _, raw = self._request(
            "POST",
            "/evaluate",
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
            "/evaluate",
            body=body,
            headers={"Content-Type": "application/json", "Content-Length": "abc"},
        )
        self.assertEqual(status, 400)
        err = json.loads(raw.decode("utf-8"))["error"]
        self.assertEqual(err["code"], "BAD_REQUEST")

    def test_404_missing_route(self):
        status, _, raw = self._request("GET", "/not-exist")
        self.assertEqual(status, 404)
        err = json.loads(raw.decode("utf-8"))["error"]
        self.assertEqual(err["code"], "NOT_FOUND")

    def test_411_missing_content_length(self):
        import socket
        with socket.create_connection(("127.0.0.1", self.port), timeout=5) as sock:
            req = (
                "POST /evaluate HTTP/1.1\r\n"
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
                "/evaluate",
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
            "/evaluate",
            body=body,
            headers={"Content-Type": "text/plain", "Content-Length": str(len(body))},
        )
        self.assertEqual(status, 415)
        err = json.loads(raw.decode("utf-8"))["error"]
        self.assertEqual(err["code"], "UNSUPPORTED_MEDIA_TYPE")

    def test_422_unknown_keys(self):
        body = json.dumps({"evidence": [], "requirements": [], "rogue": 1}).encode("utf-8")
        status, _, raw = self._request(
            "POST",
            "/evaluate",
            body=body,
            headers={"Content-Type": "application/json", "Content-Length": str(len(body))},
        )
        self.assertEqual(status, 422)
        err = json.loads(raw.decode("utf-8"))["error"]
        self.assertEqual(err["code"], "UNPROCESSABLE_ENTITY")

    def test_422_invalid_structure(self):
        body = json.dumps({"evidence": "not-list", "requirements": []}).encode("utf-8")
        status, _, raw = self._request(
            "POST",
            "/evaluate",
            body=body,
            headers={"Content-Type": "application/json", "Content-Length": str(len(body))},
        )
        self.assertEqual(status, 422)
        err = json.loads(raw.decode("utf-8"))["error"]
        self.assertEqual(err["code"], "UNPROCESSABLE_ENTITY")

    def test_errors_without_stack_traces_or_paths(self):
        status, _, raw = self._request(
            "POST",
            "/evaluate",
            body=b"{bad",
            headers={"Content-Type": "application/json", "Content-Length": "4"},
        )
        self.assertEqual(status, 400)
        text = raw.decode("utf-8")
        self.assertNotIn("Traceback", text)
        self.assertNotIn("C:\\", text)
        self.assertNotIn("/Users/", text)

    def test_health_without_invoking_engine(self):
        with patch.object(app, "run_audit", side_effect=AssertionError("Should not run")):
            status, _, raw = self._request("GET", "/health")
        self.assertEqual(status, 200)
        data = json.loads(raw.decode("utf-8"))
        self.assertEqual(data.get("status"), "ok")


class TestEngineIsolation(unittest.TestCase):
    def test_engine_isolated_on_http_failures(self):
        with patch.object(app, "run_audit", side_effect=AssertionError("Should not run")):
            srv = ThreadingHTTPServer(("127.0.0.1", 0), app.Handler)
            port = srv.server_address[1]
            t = threading.Thread(target=srv.serve_forever, daemon=True)
            t.start()
            try:
                conn = HTTPConnection("127.0.0.1", port, timeout=5)
                conn.request("POST", "/evaluate", body=b"{bad", headers={"Content-Type": "application/json", "Content-Length": "4"})
                r1 = conn.getresponse()
                r1.read()
                self.assertEqual(r1.status, 400)

                conn.request("POST", "/evaluate", body=b"{}", headers={"Content-Type": "text/plain", "Content-Length": "2"})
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
        with patch.object(app, "run_audit", side_effect=AssertionError("Should not run")):
            srv = ThreadingHTTPServer(("127.0.0.1", 0), app.Handler)
            port = srv.server_address[1]
            t = threading.Thread(target=srv.serve_forever, daemon=True)
            t.start()
            try:
                body = json.dumps({"evidence": [], "requirements": [], "extra": 1}).encode("utf-8")
                conn = HTTPConnection("127.0.0.1", port, timeout=5)
                conn.request("POST", "/evaluate", body=body, headers={"Content-Type": "application/json", "Content-Length": str(len(body))})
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
                    "evidence": [secret_marker],
                    "requirements": [{"requirement": secret_marker, "evidence": secret_marker}],
                }).encode("utf-8")
                conn = HTTPConnection("127.0.0.1", port, timeout=5)
                conn.request("POST", "/evaluate", body=body, headers={"Content-Type": "application/json", "Content-Length": str(len(body))})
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



class TestRulesFailClosedAndSha256(unittest.TestCase):
    def test_load_rules_valid_and_sha256_matches_file(self):
        rules_path = Path(__file__).resolve().parent.parent / "rules.json"
        rules, sha_hex = runner.load_rules(rules_path)
        self.assertEqual(len(sha_hex), 64)
        self.assertEqual(sha_hex, runner.get_rules_sha256(rules_path))
        self.assertIn("mcp", rules["prohibited_equivalences"])
        self.assertIn("passion", rules["noise_keywords"])
        self.assertEqual(rules["thresholds"]["approve_at_or_above"], 75.0)

    def test_load_rules_rejects_invalid_cases(self):
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            base_valid = json.loads((Path(__file__).resolve().parent.parent / "rules.json").read_text(encoding="utf-8"))

            missing = tmp_path / "missing.json"
            with self.assertRaises(FileNotFoundError):
                runner.load_rules(missing)

            bom_file = tmp_path / "bom.json"
            bom_file.write_bytes(b"\xef\xbb\xbf{}")
            with self.assertRaises(ValueError):
                runner.load_rules(bom_file)

            bad_json = tmp_path / "bad.json"
            bad_json.write_bytes(b"{not-json")
            with self.assertRaises(ValueError):
                runner.load_rules(bad_json)

            bad_depth = dict(base_valid, max_depth=5)
            p_depth = tmp_path / "bad_depth.json"
            p_depth.write_bytes(json.dumps(bad_depth).encode("utf-8"))
            with self.assertRaises(ValueError):
                runner.load_rules(p_depth)

            bad_thresh = dict(base_valid, thresholds={"noise_fail_below": 80.0, "approve_at_or_above": 50.0})
            p_thresh = tmp_path / "bad_thresh.json"
            p_thresh.write_bytes(json.dumps(bad_thresh).encode("utf-8"))
            with self.assertRaises(ValueError):
                runner.load_rules(p_thresh)

            overlap_eq = {
                "valid": {"mcp": "custom"},
                "prohibited": ["mcp"],
            }
            p_overlap = dict(base_valid, equivalences=overlap_eq)
            f_overlap = tmp_path / "overlap.json"
            f_overlap.write_bytes(json.dumps(p_overlap).encode("utf-8"))
            with self.assertRaises(ValueError):
                runner.load_rules(f_overlap)

            unnorm_noise = dict(base_valid, noise_keywords=["UpperCase Noise"])
            f_unnorm = tmp_path / "unnorm.json"
            f_unnorm.write_bytes(json.dumps(unnorm_noise).encode("utf-8"))
            with self.assertRaises(ValueError):
                runner.load_rules(f_unnorm)

            oversized = tmp_path / "oversized.json"
            oversized.write_bytes(b"x" * (runner.MAX_RULES_BYTES + 1))
            with self.assertRaises(ValueError):
                runner.load_rules(oversized)

    def test_custom_rules_threshold_and_criteria_consistency(self):
        root = Path(__file__).resolve().parent.parent
        criteria_text = (root / "criteria.md").read_text(encoding="utf-8")
        self.assertIn("MAX_DEPTH = 3", criteria_text)
        self.assertIn("50.0%", criteria_text)
        self.assertIn("75.0%", criteria_text)

        rules, _ = runner.load_rules(root / "rules.json")
        strict_rules = dict(rules, thresholds={"noise_fail_below": 60.0, "approve_at_or_above": 75.0})
        case = {
            "evidence": ["ev1"],
            "requirements": [
                {"type": "indispensable", "requirement": "R1", "evidence": "ev1"},
                {"type": "indispensable", "requirement": "R2", "evidence": "ev_missing"},
            ],
        }
        res_base = runner.run_audit(case, root / "criteria.md", rules=rules)
        res_strict = runner.run_audit(case, root / "criteria.md", rules=strict_rules)
        self.assertEqual(res_base["status"], "REQUIRES_HITL")
        self.assertEqual(res_strict["status"], "NOISE_FAIL")

    def test_health_exposes_rules_sha256_and_startup_logs_it(self):
        srv = app.ThreadingHTTPServer(("127.0.0.1", 0), app.Handler)
        port = srv.server_address[1]
        t = threading.Thread(target=srv.serve_forever, daemon=True)
        t.start()
        try:
            conn = HTTPConnection("127.0.0.1", port, timeout=5)
            conn.request("GET", "/health")
            resp = conn.getresponse()
            raw = resp.read()
            conn.close()
        finally:
            srv.shutdown()
            srv.server_close()
            t.join(timeout=2)

        self.assertEqual(resp.status, 200)
        payload = json.loads(raw.decode("utf-8"))
        self.assertEqual(payload.get("rules_sha256"), app.RULES_SHA256)
        self.assertEqual(len(payload.get("rules_sha256", "")), 64)
        app_src = (Path(__file__).resolve().parent.parent / "app.py").read_text(encoding="utf-8")
        self.assertIn("rules_sha256={RULES_SHA256}", app_src)



class TestRulesAndExamplesIntegrity(unittest.TestCase):
    ROOT = Path(__file__).resolve().parent.parent

    def _load(self, name):
        return json.loads((self.ROOT / name).read_text(encoding="utf-8"))

    def test_load_rules_rejects_duplicate_keys(self):
        raw = (self.ROOT / "rules.json").read_text(encoding="utf-8")
        duplicated = raw.replace(
            '"max_depth": 3,',
            '"max_depth": 3,' + chr(10) + '  "thresholds": {"noise_fail_below": 1, "approve_at_or_above": 2},',
            1,
        )
        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp) / "dup.json"
            target.write_text(duplicated, encoding="utf-8")
            with self.assertRaises(ValueError):
                runner.load_rules(target)

    def test_app_exits_cleanly_with_invalid_rules(self):
        import os
        import subprocess
        import sys
        env = dict(os.environ, N3N_RULES=str(self.ROOT / "does-not-exist.json"))
        proc = subprocess.run(
            [sys.executable, str(self.ROOT / "app.py")],
            capture_output=True, text=True, env=env, timeout=15,
        )
        self.assertNotEqual(proc.returncode, 0)
        self.assertIn("n3n error", proc.stderr)
        self.assertNotIn("Traceback", proc.stderr)

    def test_criteria_md_defaults_match_rules_json(self):
        import re
        text = (self.ROOT / "criteria.md").read_text(encoding="utf-8")
        rules, _ = runner.load_rules(self.ROOT / "rules.json")
        trad = re.search(r"`IND_TRAD` \(`([0-9.]+)`\)", text)
        low = re.search(r"below `([0-9.]+)%`", text)
        high = re.search(r"`>= ([0-9.]+)%`", text)
        self.assertTrue(trad and low and high)
        self.assertEqual(float(trad.group(1)), rules["weights"]["IND_TRAD"])
        self.assertEqual(float(low.group(1)), rules["thresholds"]["noise_fail_below"])
        self.assertEqual(float(high.group(1)), rules["thresholds"]["approve_at_or_above"])

    def test_sample_reports_match_real_engine_output(self):
        criteria = self.ROOT / "criteria.md"
        default_rules, _ = runner.load_rules(self.ROOT / "rules.json")
        grant_rules, _ = runner.load_rules(self.ROOT / "examples" / "rules.grant.json")
        self.assertEqual(
            runner.run_audit(self._load("examples/sample_case.json"), criteria, rules=default_rules),
            self._load("examples/sample_report.json"),
        )
        self.assertEqual(
            runner.run_audit(self._load("examples/sample_case.grant.json"), criteria, rules=grant_rules),
            self._load("examples/sample_report.grant.json"),
        )

    def test_same_case_different_rules_different_verdict(self):
        criteria = self.ROOT / "criteria.md"
        case = self._load("examples/sample_case.grant.json")
        default_rules, _ = runner.load_rules(self.ROOT / "rules.json")
        grant_rules, _ = runner.load_rules(self.ROOT / "examples" / "rules.grant.json")
        self.assertEqual(runner.run_audit(case, criteria, rules=default_rules)["status"], "APPROVED")
        self.assertEqual(runner.run_audit(case, criteria, rules=grant_rules)["status"], "REQUIRES_HITL")

    def test_noise_fail_example_matches_real_output(self):
        criteria = self.ROOT / "criteria.md"
        rules, _ = runner.load_rules(self.ROOT / "rules.json")
        report = runner.run_audit(self._load("examples/sample_case.noise_fail.json"), criteria, rules=rules)
        self.assertEqual(report["status"], "NOISE_FAIL")
        self.assertEqual(report, self._load("examples/sample_report.noise_fail.json"))

    def test_noise_and_prohibited_match_whole_phrase_only(self):
        criteria = self.ROOT / "criteria.md"
        case = {
            "evidence": ["a"],
            "requirements": [
                {"requirement": "Passion for innovation", "evidence": "a"},
                {"requirement": "passion", "evidence": "a"},
                {"requirement": "RAG pipelines in production"},
            ],
        }
        res = runner.run_audit(case, criteria)
        self.assertEqual(res["indispensable_score"], "1/2")
        self.assertEqual(len(res["critical_findings"]), 1)


if __name__ == "__main__":
    unittest.main()

