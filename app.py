from urllib.parse import urlsplit
import json
import logging
import os
import time
import uuid
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from runner import load_rules, run_audit, validate_input

BASE_DIR = Path(__file__).resolve().parent
RULES_PATH = Path(os.environ.get("N3N_RULES", str(BASE_DIR / "rules.json")))
ACTIVE_RULES, RULES_SHA256 = load_rules(RULES_PATH)
CRITERIA_PATH = BASE_DIR / "criteria.md"
PORT = int(os.environ.get("N3N_PORT", "8765"))
HOST = os.environ.get("N3N_HOST", "127.0.0.1")
MAX_REQUEST_BYTES = 1_048_576

VALID_ROOT_KEYS = {"evidence", "requirements"}
VALID_REQUIREMENT_KEYS = {"type", "requirement", "evidence", "via_translation", "highlight_noise"}

logger = logging.getLogger("n3n")
if not logger.handlers:
    _handler = logging.StreamHandler()
    _handler.setFormatter(logging.Formatter("%(asctime)s %(levelname)s %(message)s"))
    logger.addHandler(_handler)
    logger.setLevel(logging.INFO)


HTML_PAGE = """<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1" />
  <title>n3n — Overview</title>
  <style>
    * { box-sizing: border-box; margin: 0; padding: 0; }
    body {
      min-height: 100vh;
      background: #0d1015;
      color: #e6edf3;
      font-family: system-ui, -apple-system, sans-serif;
      display: grid;
      place-items: center;
      padding: 24px;
    }
    .cover {
      display: flex;
      flex-direction: column;
      align-items: center;
      gap: 18px;
      text-align: center;
    }
    .icon-btn {
      background: transparent;
      border: 1px solid #263040;
      border-radius: 16px;
      padding: 28px 34px;
      cursor: pointer;
      transition: transform 0.15s ease, border-color 0.15s ease, background 0.15s ease;
    }
    .icon-btn:hover {
      transform: translateY(-2px);
      border-color: #58a6ff;
      background: #131922;
    }
    .title {
      font-size: 1.15rem;
      letter-spacing: 0.14em;
      text-transform: uppercase;
      color: #9fb1c6;
    }
    .panel {
      display: none;
      margin-top: 20px;
      width: min(560px, 92vw);
      background: #131922;
      border: 1px solid #263040;
      border-radius: 12px;
      padding: 16px;
      text-align: left;
    }
    .panel.open { display: block; }
    textarea {
      width: 100%;
      min-height: 160px;
      background: #0d1015;
      color: #e6edf3;
      border: 1px solid #263040;
      border-radius: 8px;
      padding: 10px;
      font-family: ui-monospace, Consolas, monospace;
      font-size: 0.85rem;
    }
    .actions {
      display: flex;
      gap: 10px;
      margin-top: 10px;
    }
    button.action {
      background: #1f6feb;
      color: #fff;
      border: none;
      border-radius: 8px;
      padding: 8px 14px;
      cursor: pointer;
      font-weight: 600;
    }
    button.action:disabled { opacity: 0.65; cursor: wait; }
    pre {
      margin-top: 12px;
      background: #0d1015;
      border: 1px solid #263040;
      border-radius: 8px;
      padding: 12px;
      font-size: 0.85rem;
      overflow-x: auto;
      white-space: pre-wrap;
    }
  </style>
</head>
<body>
  <main class="cover">
    <button class="icon-btn" id="btnIcon" title="Open n3n engine" aria-label="n3n pyramid icon">
      <svg width="120" height="104" viewBox="0 0 120 104" fill="none" xmlns="http://www.w3.org/2000/svg">
        <polygon points="60,8 112,96 8,96" stroke="#58a6ff" stroke-width="3.5" fill="#16202e" />
        <line x1="25" y1="68" x2="95" y2="68" stroke="#30363d" stroke-width="2" />
        <line x1="42" y1="39" x2="78" y2="39" stroke="#30363d" stroke-width="2" />
        <polygon points="60,8 78,39 42,39" fill="#58a6ff" fill-opacity="0.22" />
      </svg>
    </button>
    <div class="title">n3n</div>

    <section class="panel" id="panel">
      <textarea id="jsonInput">{
  "evidence": [
    "deterministic audit with MAX_DEPTH=3 cutoff",
    "strict JSON output schema validation"
  ],
  "requirements": [
    {
      "type": "indispensable",
      "requirement": "Deterministic audit with MAX_DEPTH=3 cutoff",
      "evidence": "deterministic audit with MAX_DEPTH=3 cutoff"
    },
    {
      "type": "indispensable",
      "requirement": "Strict JSON output schema validation",
      "evidence": "strict JSON output schema validation"
    },
    {
      "type": "indispensable",
      "requirement": "MCP server implementation",
      "evidence": ""
    }
  ]
}</textarea>
      <div class="actions">
        <button class="action" id="btnEvaluate">Evaluate</button>
      </div>
      <pre id="result" role="status" aria-live="polite">{}</pre>
    </section>
  </main>

  <script>
    const btnIcon = document.getElementById("btnIcon");
    const panel = document.getElementById("panel");
    const btnEvaluate = document.getElementById("btnEvaluate");
    const jsonInput = document.getElementById("jsonInput");
    const result = document.getElementById("result");

    btnIcon.addEventListener("click", () => {
      panel.classList.toggle("open");
    });

    btnEvaluate.addEventListener("click", async () => {
      let payload;
      try {
        payload = JSON.parse(jsonInput.value);
      } catch {
        result.textContent = JSON.stringify({
          error: "Invalid JSON. Check commas, quotes, and braces."
        }, null, 2);
        return;
      }

      btnEvaluate.disabled = true;
      btnEvaluate.textContent = "Evaluating\u2026";
      result.textContent = "Running evaluation\u2026";

      try {
        const resp = await fetch("/evaluate", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify(payload)
        });
        const text = await resp.text();
        let data;
        try {
          data = JSON.parse(text);
        } catch {
          throw new Error("Server returned an invalid response.");
        }

        if (!resp.ok) {
          result.textContent = JSON.stringify({
            error: data.error || `Request failed (HTTP ${resp.status}).`
          }, null, 2);
          return;
        }

        result.textContent = JSON.stringify(data, null, 2);
      } catch (err) {
        result.textContent = JSON.stringify({
          error: err instanceof TypeError
            ? "Could not connect to server. Confirm n3n is running and try again."
            : err.message
        }, null, 2);
      } finally {
        btnEvaluate.disabled = false;
        btnEvaluate.textContent = "Evaluate";
      }
    });
  </script>
</body>
</html>
"""


class Handler(BaseHTTPRequestHandler):
    server_version = "n3n/1.1"
    timeout = 10

    def _begin(self) -> None:
        self._path = urlsplit(self.path).path or "/"
        self._start = time.perf_counter()
        self._request_id = uuid.uuid4().hex[:12]
        self._logged = False

    def _log_once(self, status: int, exception_type: str | None = None) -> None:
        if self._logged:
            return
        self._logged = True
        self._log_operation(self._request_id, self._path, status, self._start, exception_type)

    def _send(self, status: int, content_type: str, body: bytes,
              exception_type: str | None = None) -> None:
        self._log_once(status, exception_type)
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        if status >= 400:
            self.send_header("Connection", "close")
            self.close_connection = True
        self.end_headers()
        self.wfile.write(body)

    def _respond_json(self, status: int, data: dict, exception_type: str | None = None) -> None:
        body = json.dumps(data, indent=2, ensure_ascii=False).encode("utf-8")
        self._send(status, "application/json; charset=utf-8", body, exception_type)

    def _respond_error(self, status: int, code: str, message: str,
                       exception_type: str | None = None) -> None:
        self._respond_json(status, {"error": {"code": code, "message": message}}, exception_type)

    def _log_operation(self, request_id: str, path: str, status: int, start: float,
                       exception_type: str | None = None) -> None:
        latency_ms = int((time.perf_counter() - start) * 1000)
        parts = [
            f"request_id={request_id}",
            f"path={path}",
            f"status={status}",
            f"latency_ms={latency_ms}",
        ]
        if exception_type:
            parts.append(f"exception={exception_type}")
        logger.info(" ".join(parts))

    def do_POST(self):
        path = urlsplit(self.path).path or "/"
        start = time.perf_counter()
        request_id = uuid.uuid4().hex[:12]
        try:
            self._do_post_evaluate(start, request_id)
        except Exception as exc:
            self._respond_error(500, "INTERNAL_ERROR", "Could not complete evaluation due to an internal error.")
            self._log_operation(request_id, path, 500, start, exception_type=type(exc).__name__)

    def _do_post_evaluate(self, start: float, request_id: str) -> None:
        path = urlsplit(self.path).path or "/"
        if path != "/evaluate":
            self._respond_error(404, "NOT_FOUND", "Route not found.")
            self._log_operation(request_id, path, 404, start)
            return

        if self.headers.get_content_type() != "application/json":
            self._respond_error(415, "UNSUPPORTED_MEDIA_TYPE", "Content-Type must be application/json.")
            self._log_operation(request_id, path, 415, start)
            return

        raw_length = self.headers.get("Content-Length")
        if raw_length is None:
            self._respond_error(411, "LENGTH_REQUIRED", "Request must specify Content-Length.")
            self._log_operation(request_id, path, 411, start)
            return

        try:
            length = int(raw_length)
        except (TypeError, ValueError):
            self._respond_error(400, "BAD_REQUEST", "Invalid Content-Length value.")
            self._log_operation(request_id, path, 400, start)
            return

        if length < 0:
            self._respond_error(400, "BAD_REQUEST", "Invalid Content-Length value.")
            self._log_operation(request_id, path, 400, start)
            return
        if length > MAX_REQUEST_BYTES:
            self._respond_error(413, "PAYLOAD_TOO_LARGE", "Request body exceeds maximum size (1 MiB).")
            self._log_operation(request_id, path, 413, start)
            return

        try:
            raw = self.rfile.read(length).decode("utf-8-sig")
            case_data = json.loads(raw)
        except (UnicodeDecodeError, json.JSONDecodeError):
            self._respond_error(400, "BAD_REQUEST", "Request body must be valid UTF-8 JSON.")
            self._log_operation(request_id, path, 400, start)
            return

        input_error = validate_input(case_data)
        if input_error:
            self._respond_error(422, "UNPROCESSABLE_ENTITY", input_error)
            self._log_operation(request_id, path, 422, start)
            return

        try:
            report = run_audit(case_data, CRITERIA_PATH, rules=ACTIVE_RULES)
        except Exception as exc:
            self._respond_error(500, "INTERNAL_ERROR", "Could not complete evaluation due to an internal error.")
            self._log_operation(request_id, path, 500, start, exception_type=type(exc).__name__)
            return

        self._respond_json(200, report)
        self._log_operation(request_id, path, 200, start)

    def do_GET(self):
        self._begin()
        try:
            if self._path in ("/", "/index.html"):
                self._send(200, "text/html; charset=utf-8", HTML_PAGE.encode("utf-8"))
            elif self._path == "/health":
                self._respond_json(200, {"status": "ok", "service": "n3n", "rules_sha256": RULES_SHA256})
            else:
                self._respond_error(404, "NOT_FOUND", "Route not found.")
        except Exception as exc:
            if not self._logged:
                self._respond_error(500, "INTERNAL_ERROR",
                                    "Could not complete request due to an internal error.",
                                    exception_type=type(exc).__name__)

    def do_POST(self):
        self._begin()
        try:
            self._do_post_evaluate()
        except Exception as exc:
            if not self._logged:
                self._respond_error(500, "INTERNAL_ERROR",
                                    "Could not complete evaluation due to an internal error.",
                                    exception_type=type(exc).__name__)

    def _do_post_evaluate(self) -> None:
        if self._path != "/evaluate":
            self._respond_error(404, "NOT_FOUND", "Route not found.")
            return

        if self.headers.get_content_type() != "application/json":
            self._respond_error(415, "UNSUPPORTED_MEDIA_TYPE", "Content-Type must be application/json.")
            return

        raw_length = self.headers.get("Content-Length")
        if raw_length is None:
            self._respond_error(411, "LENGTH_REQUIRED", "Request must specify Content-Length.")
            return

        try:
            length = int(raw_length)
        except (TypeError, ValueError):
            self._respond_error(400, "BAD_REQUEST", "Invalid Content-Length value.")
            return

        if length < 0:
            self._respond_error(400, "BAD_REQUEST", "Invalid Content-Length value.")
            return
        if length > MAX_REQUEST_BYTES:
            self._respond_error(413, "PAYLOAD_TOO_LARGE", "Request body exceeds maximum size (1 MiB).")
            return

        try:
            raw = self.rfile.read(length).decode("utf-8-sig")
            case_data = json.loads(raw)
        except (UnicodeDecodeError, json.JSONDecodeError):
            self._respond_error(400, "BAD_REQUEST", "Request body must be valid UTF-8 JSON.")
            return

        input_error = validate_input(case_data)
        if input_error:
            self._respond_error(422, "UNPROCESSABLE_ENTITY", input_error)
            return

        try:
            report = run_audit(case_data, CRITERIA_PATH)
        except Exception as exc:
            self._respond_error(500, "INTERNAL_ERROR",
                                "Could not complete evaluation due to an internal error.",
                                exception_type=type(exc).__name__)
            return

        self._respond_json(200, report)

    def log_message(self, format, *args):
        return


def run():
    server = ThreadingHTTPServer((HOST, PORT), Handler)
    logger.info(f"startup service=n3n rules_sha256={RULES_SHA256}")
    print(f"n3n running at http://{HOST}:{PORT} (rules_sha256={RULES_SHA256})")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()


if __name__ == "__main__":
    run()
