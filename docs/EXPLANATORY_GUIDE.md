[<- Back to README](../README.md) | [Next: Errors and Improvements ->](./ERRORS_AND_IMPROVEMENTS.md)

# Explanatory Guide: `n3n`

## 1. Purpose and Scope
`n3n` is a deterministic evaluation engine with a local web UI and lightweight HTTP API, built on the Python standard library (`3.10+`) for local execution (`127.0.0.1`, default port `8765`). It evaluates structured payloads against configurable rules (`rules.json`, documented in `criteria.md`) through `runner.py` under `fail-closed` validation and Human-in-the-Loop (`HITL`) oversight.

## 2. Core Components
- `app.py` (`v1.1`): Local HTTP server, web UI, input validation, and operational logging.
- `runner.py`: Deterministic evaluation engine (`MAX_DEPTH = 3`).
- `rules.json`: Default executable rules (partial-translation weight, thresholds, equivalences, noise keywords). Loaded once at startup with `fail-closed` validation; selectable with `--rules` (CLI) or `N3N_RULES` (server).
- `criteria.md`: Human-readable evaluation criteria; its default weights and thresholds are kept in sync with `rules.json` by a unit test.
- `examples/`: Sample cases, rules, and reports (default rules and a call-specific `grant` ruleset).
- `tests/test_n3n.py`: `unittest` verification suite (see [Tests and Measurements](./TESTS_AND_MEASUREMENTS.md) for the current count).

## 3. Endpoints and Operating Rules
- `GET /health`: Service health check with no side effects; includes `rules_sha256` (hash of the active rules file).
- `GET /` and `GET /index.html`: Serves the local `n3n` web interface.
- `POST /evaluate`: Evaluates a structured input with the active rules via `runner.py`. Clients cannot send rules; unknown keys are rejected.
  - Requires `Content-Type: application/json`.
  - Maximum payload size: `1 MiB` (`1,048,576` bytes).
  - `fail-closed` validation: Rejects unrecognized keys, invalid types, or invalid structures before running the evaluator, returning `{"error": {"code": "ERROR_CODE", "message": "Error description."}}`.

## 4. Human-in-the-Loop (`HITL`) Gate
1. **`fail-closed` input validation:** Malformed inputs are rejected before evaluation.
2. **`HITL` gate:** Partial translations, verifiable gaps, or insufficient coverage trigger `REQUIRES_HITL` instead of automatic approval.
3. **Responsible decision:** Final approval, document verification, and operational decisions always rest with the human reviewer.

## 5. Rules and Traceability
- `noise_keywords`, `equivalences.prohibited`, and `equivalences.valid` match the **whole requirement phrase** (normalized: case- and space-insensitive), not substrings.
- `max_depth` in `rules.json` is an assertion: any value other than `3` aborts loading.
- Invalid rules (unknown or duplicate keys, wrong types, overlapping lists, inverted thresholds, BOM, oversized file) stop the server or CLI with a clean error; there is no fallback to defaults.
- `rules_sha256` identifies which rules produced a verdict. Review `rules.json` changes like code changes.

## 6. Local Usage Example
```bash
git clone [https://github.com/Cris-Diaz-EP/n3n.git](https://github.com/Cris-Diaz-EP/n3n.git)
cd n3n
python runner.py --case examples/sample_case.json --criteria criteria.md
```
