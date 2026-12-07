# Documentación Maestra — Proyecto n3n

## Propósito y arquitectura
- Motor de evaluación determinista en `runner.py` guiado por `criterios.md`.
- Interfaz HTTP local en `app.py` (v1.1) expuesta sobre el motor sin alterar el núcleo de evaluación.

## Endpoints y comportamiento HTTP
- `GET /health`: verificación de estado sin efectos secundarios.
- `POST /evaluar`: validación *fail-closed*, límite de payload de 1 MB y respuestas de error con estructura uniforme `{"error": {"code": "...", "message": "..."}}`.

## Seguridad, observabilidad y pruebas
- Registro de eventos con `request_id`, ruta, estado y latencia sin exponer *payloads* ni evidencias sensibles.
- Suite de pruebas unitarias en `tests/test_n3n.py` (28 pruebas en `unittest`).
