# n3n

[![Unit Tests](https://github.com/Cris-Diaz-EP/n3n/actions/workflows/tests.yml/badge.svg)](https://github.com/Cris-Diaz-EP/n3n/actions/workflows/tests.yml)
[![License: MIT](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE)
![Python 3.10+](https://img.shields.io/badge/python-3.10%2B-blue)

🌐 *Languages:* [English](README.md) | [Español](README.es.md) | [简体中文](README.zh-CN.md)

Deterministic evaluation engine with a local web UI and lightweight HTTP API, featuring `fail-closed` input validation, safe operational logging, and Human-in-the-Loop (`HITL`) oversight for ambiguous cases.

> **Repository documentation (in order):**
> 1. [Explanatory Guide](./docs/EXPLANATORY_GUIDE.md)
> 2. [Errors and Improvements](./docs/ERRORS_AND_IMPROVEMENTS.md)
> 3. [Tests and Measurements](./docs/TESTS_AND_MEASUREMENTS.md)

## Purpose & Example

`n3n` evaluates declared evidence against structured technical requirements under strict deterministic bounds (`MAX_DEPTH = 3`), rejecting malformed payloads before scoring (`fail-closed`) and routing partial translations or ambiguous gaps to human oversight (`HITL`).

Run the included sample case (`examples/sample_case.json`):

```bash
python runner.py --case examples/sample_case.json --criteria criteria.md
```


Verified output (`examples/sample_report.json`): `status = REQUIRES_HITL`, `indispensable_score = 3.4/5`, `step_cost = 3`.

## Requirements
- Python 3.10 or higher (uses the Python standard library only).
- Git (optional, for cloning and updating the repository).

## Local Installation and Execution

1. Clone the repository:
   ```bash
   git clone https://github.com/Cris-Diaz-EP/n3n.git
   cd n3n
   ```

2. Start the web UI and HTTP API:
   ```bash
   python app.py
   ```
   By default it listens on `127.0.0.1` port `8765` (`http://127.0.0.1:8765`).

## Endpoints

### `GET /health`
Checks service health without side effects.

### `POST /evaluate`
Evaluates a structured payload against `criteria.md` via `runner.py`.
- Requires `Content-Type: application/json`.
- Maximum body size: `1 MiB` (`1,048,576` bytes).
- `fail-closed` validation: rejects unknown keys, invalid types, or invalid structures in root and requirement items before invoking the evaluator.
- Uniform error format:
  ```json
  {"error": {"code": "ERROR_CODE", "message": "Error description."}}
  ```

## Human-in-the-Loop (`HITL`) Oversight

1. **`fail-closed` validation:** Invalid JSON, oversized payloads, malformed structures, or invalid types are rejected before invoking `runner.py`.
2. **`HITL` gate:** Partial translations, verifiable gaps, or insufficient coverage can return `REQUIRES_HITL` instead of automatic approval.
3. **Responsible decision:** The engine produces a deterministic verdict and suggested action, while final approval, document verification, and operational decisions remain with the human reviewer.

## Transparency, Governance & AI Footprint

- **Private AI Governance Protocol:** `n3n` was designed, structured, and audited using the author's proprietary AI governance protocol (`fail-closed` boundaries, deterministic execution, zero fabricated evidence, and mandatory `HITL` review). For intellectual property protection and methodological integrity, the source code, internal rules, and documentation of that governance protocol remain strictly private.
- **Zero Runtime Token Consumption:** At runtime (`app.py` and `runner.py`), `n3n` runs 100% deterministically on the Python standard library with zero LLM API calls (`0` tokens per evaluation).
- **Development Assistance & Estimated Footprint:** During auditing, test design, and documentation work, **Google Gemini (Google AI Plus plan, 128k context window)** was used strictly as an assistive tool under human supervision (`HITL`).
  - *Estimated development footprint:* `~79,360` tokens estimated across `~2.1` hours of active audit, testing, and release review (`~1` hour prior session + `63` minutes post-reset from `03:43` to `04:46` on `2026-12-11`, approximated from ~62% cumulative session quota usage—`40%` baseline + `22%` additional verification/documentation usage, including `50%` in the post-reset window—where the platform dashboard reports percentage quota rather than exact API token counts; `0` runtime LLM tokens during deterministic evaluation).

## Project Structure
- `README.md`: Executive overview and ordered links to `docs/`.
- `README.es.md`: Explanatory guide in Spanish.
- `README.zh-CN.md`: Explanatory guide in Simplified Chinese.
- `docs/EXPLANATORY_GUIDE.md`: Usage, architecture, and `HITL` gate guide.
- `docs/ERRORS_AND_IMPROVEMENTS.md`: Issue log, root causes, and applied improvements.
- `docs/TESTS_AND_MEASUREMENTS.md`: Unit test execution and recorded measurements.
- `app.py`: Local HTTP server, web UI, input validation, and operational logging (`v1.1`).
- `runner.py`: Deterministic evaluation engine (`MAX_DEPTH = 3`).
- `criteria.md`: Evaluation rules and criteria.
- `examples/sample_report.json`: Sample evaluation report output.
- `tests/test_n3n.py`: Unit test suite (`43` tests via `unittest`).

## Tests
```bash
python -m unittest discover -s tests -v
```


## About `criteria.md`
`criteria.md` documents the evaluation rules (weights, thresholds, verdicts). The values are implemented in `runner.py`; editing `criteria.md` alone does not change results (the engine only checks that it declares `MAX_DEPTH = 3`).

## Scope and Security
Designed for local use and testing (`127.0.0.1`). Before exposing over a network or in production, add authentication, HTTPS, rate limiting, and prior human authorization.

## Author and Contact

Created and maintained by:

**Cristian Felipe Gonzalez Diaz**
*(Identified as **Cris-Diaz-EP** in technical and development environments)*

- **GitHub:** [@Cris-Diaz-EP](https://github.com/Cris-Diaz-EP)
- **LinkedIn:** [Cristian Felipe Gonzalez Diaz](https://www.linkedin.com/in/cristian-gonzalez-diaz-azimut/)
- **Direct Contact:** [azimut.protocol@proton.me](mailto:azimut.protocol@proton.me)

## License
Distributed under the [MIT License](LICENSE).
