from urllib.parse import urlsplit
import json
import logging
import os
import time
import uuid
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from runner import ejecutar_auditoria

BASE_DIR = Path(__file__).resolve().parent
CRITERIOS_PATH = BASE_DIR / "criterios.md"
PORT = int(os.environ.get("N3N_PORT", "8765"))
HOST = os.environ.get("N3N_HOST", "127.0.0.1")
MAX_REQUEST_BYTES = 1_048_576

CLAVES_RAIZ_VALIDAS = {"evidencias", "requisitos"}
CLAVES_REQUISITO_VALIDAS = {"tipo", "requisito", "evidencia", "via_traduccion", "resaltar_ruido"}

logger = logging.getLogger("n3n")
if not logger.handlers:
    _handler = logging.StreamHandler()
    _handler.setFormatter(logging.Formatter("%(asctime)s %(levelname)s %(message)s"))
    logger.addHandler(_handler)
    logger.setLevel(logging.INFO)


def validar_entrada(caso: object) -> str | None:
    if not isinstance(caso, dict):
        return "La raíz del JSON debe ser un objeto."

    if "evidencias" not in caso or "requisitos" not in caso:
        return 'El JSON debe incluir las claves "evidencias" y "requisitos".'

    claves_desconocidas = set(caso.keys()) - CLAVES_RAIZ_VALIDAS
    if claves_desconocidas:
        return "Claves no reconocidas en la raiz del JSON (se rechazan por seguridad)."

    evidencias = caso.get("evidencias")
    requisitos = caso.get("requisitos")

    if not isinstance(evidencias, list) or not all(
        isinstance(evidencia, str) for evidencia in evidencias
    ):
        return '"evidencias" debe ser una lista de textos.'

    if not isinstance(requisitos, list):
        return '"requisitos" debe ser una lista.'

    for indice, item in enumerate(requisitos):
        if not isinstance(item, dict):
            return f"El requisito {indice + 1} debe ser un objeto."

        claves_desconocidas_req = set(item.keys()) - CLAVES_REQUISITO_VALIDAS
        if claves_desconocidas_req:
            return f"El requisito {indice + 1} contiene claves no reconocidas (se rechazan por seguridad)."

        for campo in ("tipo", "requisito", "evidencia"):
            if campo in item and not isinstance(item[campo], str):
                return f'El campo "{campo}" del requisito {indice + 1} debe ser texto.'

        for campo in ("via_traduccion", "resaltar_ruido"):
            if campo in item and not isinstance(item[campo], bool):
                return f'El campo "{campo}" del requisito {indice + 1} debe ser booleano.'

    return None


HTML_PAGE = """<!doctype html>
<html lang="es">
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1" />
  <title>n3n — Carátula</title>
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
    .caratula {
      display: flex;
      flex-direction: column;
      align-items: center;
      gap: 18px;
      text-align: center;
    }
    .icono-btn {
      background: transparent;
      border: 1px solid #263040;
      border-radius: 16px;
      padding: 28px 34px;
      cursor: pointer;
      transition: transform 0.15s ease, border-color 0.15s ease, background 0.15s ease;
    }
    .icono-btn:hover {
      transform: translateY(-2px);
      border-color: #58a6ff;
      background: #131922;
    }
    .titulo {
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
    .panel.abierto { display: block; }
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
    .acciones {
      display: flex;
      gap: 10px;
      margin-top: 10px;
    }
    button.accion {
      background: #1f6feb;
      color: #fff;
      border: none;
      border-radius: 8px;
      padding: 8px 14px;
      cursor: pointer;
      font-weight: 600;
    }
    button.accion:disabled { opacity: 0.65; cursor: wait; }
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
  <main class="caratula">
    <button class="icono-btn" id="btnIcono" title="Abrir motor n3n" aria-label="Ícono piramidal n3n">
      <svg width="120" height="104" viewBox="0 0 120 104" fill="none" xmlns="http://www.w3.org/2000/svg">
        <polygon points="60,8 112,96 8,96" stroke="#58a6ff" stroke-width="3.5" fill="#16202e" />
        <line x1="25" y1="68" x2="95" y2="68" stroke="#30363d" stroke-width="2" />
        <line x1="42" y1="39" x2="78" y2="39" stroke="#30363d" stroke-width="2" />
        <polygon points="60,8 78,39 42,39" fill="#58a6ff" fill-opacity="0.22" />
      </svg>
    </button>
    <div class="titulo">n3n</div>

    <section class="panel" id="panel">
      <textarea id="jsonInput">{
  "evidencias": [
    "auditoria determinista con corte MAX_DEPTH=3",
    "validacion estricta de esquema JSON de salida"
  ],
  "requisitos": [
    {
      "tipo": "indispensable",
      "requisito": "Auditoria determinista con corte MAX_DEPTH=3",
      "evidencia": "auditoria determinista con corte MAX_DEPTH=3"
    },
    {
      "tipo": "indispensable",
      "requisito": "Validacion estricta de esquema JSON de salida",
      "evidencia": "validacion estricta de esquema JSON de salida"
    },
    {
      "tipo": "indispensable",
      "requisito": "Implementacion de servidor MCP",
      "evidencia": ""
    }
  ]
}</textarea>
      <div class="acciones">
        <button class="accion" id="btnEvaluar">Evaluar</button>
      </div>
      <pre id="resultado" role="status" aria-live="polite">{}</pre>
    </section>
  </main>

  <script>
    const btnIcono = document.getElementById("btnIcono");
    const panel = document.getElementById("panel");
    const btnEvaluar = document.getElementById("btnEvaluar");
    const jsonInput = document.getElementById("jsonInput");
    const resultado = document.getElementById("resultado");

    btnIcono.addEventListener("click", () => {
      panel.classList.toggle("abierto");
    });

    btnEvaluar.addEventListener("click", async () => {
      let payload;
      try {
        payload = JSON.parse(jsonInput.value);
      } catch {
        resultado.textContent = JSON.stringify({
          error: "El JSON no es válido. Revisa comas, comillas y llaves."
        }, null, 2);
        return;
      }

      btnEvaluar.disabled = true;
      btnEvaluar.textContent = "Evaluando…";
      resultado.textContent = "Procesando evaluación…";

      try {
        const resp = await fetch("/evaluar", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify(payload)
        });
        const texto = await resp.text();
        let data;
        try {
          data = JSON.parse(texto);
        } catch {
          throw new Error("El servidor devolvió una respuesta no válida.");
        }

        if (!resp.ok) {
          resultado.textContent = JSON.stringify({
            error: data.error || `La solicitud falló (HTTP ${resp.status}).`
          }, null, 2);
          return;
        }

        resultado.textContent = JSON.stringify(data, null, 2);
      } catch (err) {
        resultado.textContent = JSON.stringify({
          error: err instanceof TypeError
            ? "No se pudo conectar con el servidor. Verifica que n3n esté en ejecución e inténtalo de nuevo."
            : err.message
        }, null, 2);
      } finally {
        btnEvaluar.disabled = false;
        btnEvaluar.textContent = "Evaluar";
      }
    });
  </script>
</body>
</html>
"""


class Handler(BaseHTTPRequestHandler):
    server_version = "n3n/1.1"

    def _responder_json(self, estado: int, datos: dict) -> None:
        body = json.dumps(datos, indent=2, ensure_ascii=False).encode("utf-8")
        self.send_response(estado)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def _responder_error(self, estado: int, codigo: str, mensaje: str) -> None:
        self._responder_json(estado, {"error": {"code": codigo, "message": mensaje}})

    def do_GET(self):
        ruta = urlsplit(self.path).path or "/"
        inicio = time.perf_counter()
        request_id = uuid.uuid4().hex[:12]
        try:
            if ruta in ("/", "/index.html"):
                body = HTML_PAGE.encode("utf-8")
                self.send_response(200)
                self.send_header("Content-Type", "text/html; charset=utf-8")
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                self.wfile.write(body)
                self._log_operativo(request_id, ruta, 200, inicio)
            elif ruta == "/health":
                self._responder_json(200, {"status": "ok", "servicio": "n3n"})
                self._log_operativo(request_id, ruta, 200, inicio)
            else:
                self._responder_error(404, "NOT_FOUND", "Ruta no encontrada.")
                self._log_operativo(request_id, ruta, 404, inicio)
        except Exception as exc:
            self._responder_error(500, "INTERNAL_ERROR", "No se pudo completar la solicitud por un error interno.")
            self._log_operativo(request_id, ruta, 500, inicio, tipo_excepcion=type(exc).__name__)

    def _log_operativo(self, request_id: str, ruta: str, estado: int, inicio: float,
                       tipo_excepcion: str | None = None) -> None:
        latencia_ms = int((time.perf_counter() - inicio) * 1000)
        partes = [
            f"request_id={request_id}",
            f"ruta={ruta}",
            f"estado={estado}",
            f"latencia_ms={latencia_ms}",
        ]
        if tipo_excepcion:
            partes.append(f"excepcion={tipo_excepcion}")
        logger.info(" ".join(partes))

    def do_POST(self):
        ruta = urlsplit(self.path).path or "/"
        inicio = time.perf_counter()
        request_id = uuid.uuid4().hex[:12]
        try:
            self._do_post_evaluar(inicio, request_id)
        except Exception as exc:
            self._responder_error(500, "INTERNAL_ERROR", "No se pudo completar la evaluación por un error interno.")
            self._log_operativo(request_id, ruta, 500, inicio, tipo_excepcion=type(exc).__name__)

    def _do_post_evaluar(self, inicio: float, request_id: str) -> None:
        if self.path != "/evaluar":
            self._responder_error(404, "NOT_FOUND", "Ruta no encontrada.")
            self._log_operativo(request_id, self.path, 404, inicio)
            return

        if self.headers.get_content_type() != "application/json":
            self._responder_error(415, "UNSUPPORTED_MEDIA_TYPE", "El tipo de contenido debe ser application/json.")
            self._log_operativo(request_id, self.path, 415, inicio)
            return

        raw_length = self.headers.get("Content-Length")
        if raw_length is None:
            self._responder_error(411, "LENGTH_REQUIRED", "La solicitud debe indicar su tamaño.")
            self._log_operativo(request_id, self.path, 411, inicio)
            return

        try:
            length = int(raw_length)
        except (TypeError, ValueError):
            self._responder_error(400, "BAD_REQUEST", "El tamaño de la solicitud no es válido.")
            self._log_operativo(request_id, self.path, 400, inicio)
            return

        if length < 0:
            self._responder_error(400, "BAD_REQUEST", "El tamaño de la solicitud no es válido.")
            self._log_operativo(request_id, self.path, 400, inicio)
            return
        if length > MAX_REQUEST_BYTES:
            self._responder_error(413, "PAYLOAD_TOO_LARGE", "La solicitud supera el tamaño máximo permitido (1 MiB).")
            self._log_operativo(request_id, self.path, 413, inicio)
            return

        try:
            raw = self.rfile.read(length).decode("utf-8-sig")
            caso_data = json.loads(raw)
        except (UnicodeDecodeError, json.JSONDecodeError):
            self._responder_error(400, "BAD_REQUEST", "El cuerpo debe contener JSON válido codificado en UTF-8.")
            self._log_operativo(request_id, self.path, 400, inicio)
            return

        error_entrada = validar_entrada(caso_data)
        if error_entrada:
            self._responder_error(422, "UNPROCESSABLE_ENTITY", error_entrada)
            self._log_operativo(request_id, self.path, 422, inicio)
            return

        try:
            reporte = ejecutar_auditoria(caso_data, CRITERIOS_PATH)
        except Exception as exc:
            self._responder_error(500, "INTERNAL_ERROR", "No se pudo completar la evaluación por un error interno.")
            self._log_operativo(request_id, self.path, 500, inicio, tipo_excepcion=type(exc).__name__)
            return

        self._responder_json(200, reporte)
        self._log_operativo(request_id, self.path, 200, inicio)

    def log_message(self, format, *args):
        return


def run():
    server = ThreadingHTTPServer((HOST, PORT), Handler)
    print(f"n3n corriendo en http://{HOST}:{PORT}")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()


if __name__ == "__main__":
    run()
