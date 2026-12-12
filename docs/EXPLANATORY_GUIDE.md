[<- Back to README](../README.md) | [Next: Errors and Improvements ->](./ERRORS_AND_IMPROVEMENTS.md)

# Explanatory Guide: `n3n`

## 1. Purpose and Scope
`n3n` is a deterministic evaluation engine with a local web UI and lightweight HTTP API, built on the Python standard library (`3.10+`) for local execution (`127.0.0.1`, default port `8765`). It evaluates structured payloads against `criteria.md` through `runner.py` under `fail-closed` validation and Human-in-the-Loop (`HITL`) oversight.

## 2. Core Components
- `app.py` (`v1.1`): Local HTTP server, web UI, input validation, and operational logging.
- `runner.py`: Deterministic evaluation engine (`MAX_DEPTH = 3`).
- `criteria.md`: Evaluation criteria, weights, and thresholds.
- `tests/test_n3n.py`: `unittest` verification suite (`33` unit tests).

## 3. Endpoints and Operating Rules
- `GET /health`: Service health check with no side effects.
- `GET /` and `GET /index.html`: Serves the local `n3n` web interface.
- `POST /evaluate`: Evaluates a structured input against `criteria.md` via `runner.py`.
  - Requires `Content-Type: application/json`.
  - Maximum payload size: `1 MiB` (`1,048,576` bytes).
  - `fail-closed` validation: Rejects unrecognized keys, invalid types, or invalid structures before running the evaluator, returning `{"error": {"code": "ERROR_CODE", "message": "Error description."}}`.

## 4. `HITL` Gate and Responsible Decision
1. **`fail-closed` validation:** Invalid JSON, oversized bodies, malformed structures, or invalid types are blocked prior to evaluation.
2. **`HITL` gate:** Partial translations, verifiable gaps, or insufficient coverage trigger `REQUIRES_HITL` instead of automatic approval.
3. **Responsible decision:** Final approval, document verification, and operational decisions always rest with the human reviewer.

## 5. Local Usage Example
```bash
git clone https://github.com/Cris-Diaz-EP/n3n.git
cd n3n
python app.py
```

---
[<- Back to README](../README.md) | [Next: Errors and Improvements ->](./ERRORS_AND_IMPROVEMENTS.md)

