# Bitacora Tecnica Interna - Proyecto n3n

Registro interno de diagnostico, correcciones aplicadas y evolucion del sistema n3n (cierre sobre main).

## 1. Fallos detectados y diagnosticados
- Divergencia de historial en Git: un commit remoto previo en origin/main genero conflictos en rebase y dejo temporalmente app.py en su version previa.
- Bloqueos en editor de consola (vim): continuar un rebase sin editor no interactivo definido retenia la consola en vim en Windows.
- BOM y expansion de caracteres en PowerShell 5.1: Set-Content -Encoding utf8 agregaba marca BOM al inicio de .gitattributes, y las comillas dobles en here-strings expandian secuencias de escape.
- Capa HTTP inicial por reforzar: runner.py operaba por CLI sin validacion fail-closed estricta, limite de carga util ni trazabilidad uniforme en HTTP.

## 2. Arreglos aplicados y verificados
- Interfaz API v1.1 (app.py): endpoint GET /health sin efectos secundarios, POST /evaluar con validacion fail-closed, limite de payload de 1 MB y errores uniformes {"error": {"code": "...", "message": "..."}}.
- Logs operativos con request_id, ruta, estado y latencia_ms, sin exponer payloads ni evidencias sensibles.
- Nucleo determinista intacto: runner.py y criterios.md sin cambios (MAX_DEPTH=3, determinismo y HITL en casos ambiguos).
- Pruebas unitarias (tests/test_n3n.py): 28 pruebas verificadas con unittest (Ran 28 tests ... OK).
- Higiene del repositorio: .gitattributes en UTF-8 sin BOM con eol=lf, .gitignore actualizado y sincronizacion con origin/main.

## 3. Mejoras futuras (Roadmap tecnico)
- Seguridad para exposicion en red: agregar autenticacion (API key o token Bearer), HTTPS y rate limiting si deja de ejecutarse solo en 127.0.0.1.
- Integracion continua (CI): agregar workflow en .github/workflows/tests.yml para ejecutar python -m unittest discover -s tests en cada push o pull request.
- Observabilidad agregada: publicar metricas de latencia y codigos de estado sin registrar contenido ni evidencias.
- Empaquetado: definir pyproject.toml si se requiere instalarlo como paquete CLI/API.
