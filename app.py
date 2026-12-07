import json
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from runner import ejecutar_auditoria

BASE_DIR = Path(__file__).resolve().parent
CRITERIOS_PATH = BASE_DIR / "criterios.md"
PORT = 8765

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
    pre {
      margin-top: 12px;
      background: #0d1015;
      border: 1px solid #263040;
      border-radius: 8px;
      padding: 12px;
      font-size: 0.85rem;
      overflow-x: auto;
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
      <pre id="resultado">{}</pre>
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
      try {
        const payload = JSON.parse(jsonInput.value);
        const resp = await fetch("/evaluar", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify(payload)
        });
        const data = await resp.json();
        resultado.textContent = JSON.stringify(data, null, 2);
      } catch (err) {
        resultado.textContent = JSON.stringify({ error: String(err) }, null, 2);
      }
    });
  </script>
</body>
</html>
"""


class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        if self.path in ("/", "/index.html"):
            body = HTML_PAGE.encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)
        else:
            self.send_response(404)
            self.end_headers()

    def do_POST(self):
        if self.path == "/evaluar":
            length = int(self.headers.get("Content-Length", "0"))
            raw = self.rfile.read(length).decode("utf-8-sig")
            caso_data = json.loads(raw)
            reporte = ejecutar_auditoria(caso_data, CRITERIOS_PATH)
            body = json.dumps(reporte, indent=2, ensure_ascii=False).encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)
        else:
            self.send_response(404)
            self.end_headers()

    def log_message(self, format, *args):
        return


def run():
    server = ThreadingHTTPServer(("127.0.0.1", PORT), Handler)
    print(f"n3n corriendo en http://127.0.0.1:{PORT}")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()


if __name__ == "__main__":
    run()