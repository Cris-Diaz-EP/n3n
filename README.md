# n3n ? Overview & Guide

?? *Languages:* [English](README.md) | [Espa?ol](README.es.md) | [????](README.zh-CN.md)

[![Unit Tests](https://github.com/Cris-Diaz-EP/n3n/actions/workflows/tests.yml/badge.svg)](https://github.com/Cris-Diaz-EP/n3n/actions/workflows/tests.yml)
[![License: MIT](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE)
![Python 3.10+](https://img.shields.io/badge/python-3.10%2B-blue)

Deterministic evaluation engine with a local web UI and lightweight HTTP API, featuring `fail-closed` input validation, safe operational logging, and Human-in-the-Loop (`HITL`) oversight for ambiguous cases.

> **Repository documentation (in order):**
> 1. [Explanatory Guide](./docs/EXPLANATORY_GUIDE.md)
> 2. [Errors and Improvements](./docs/ERRORS_AND_IMPROVEMENTS.md)
> 3. [Tests and Measurements](./docs/TESTS_AND_MEASUREMENTS.md)

## What problem does it solve?

Grant, contest, and API-based calls usually list required criteria and ask applicants to back each one with evidence. `n3n` automates the mechanical first pass of that check. You send the declared evidence and the list of criteria; it returns a deterministic verdict (same input and rules, same output, no LLM calls) showing which criteria are verified, which are only partially covered (translation/equivalence), which are real gaps, and which are noise.

It never approves ambiguous cases on its own: those return `REQUIRES_HITL` for a human reviewer. It follows the principles of the Protocolo Azimut: `fail-closed` validation, bounded execution (`MAX_DEPTH = 3`), and human decision-making.

## Quick start

Requires Python 3.10+ and the standard library only (no dependencies).

```bash
git clone [https://github.com/Cris-Diaz-EP/n3n.git](https://github.com/Cris-Diaz-EP/n3n.git)
cd n3n
python runner.py --case examples/sample_case.json
```

To use the web UI and HTTP API instead:

```bash
python app.py
```

It listens on `http://127.0.0.1:8765` by default.

## Example

`examples/sample_case.json` (5 declared evidences, 7 requirements) evaluated with the default rules produces `examples/sample_report.json`:

```json
{
  "status": "REQUIRES_HITL",
  "indispensable_score": "3.4/5",
  "critical_findings": [
    "Pending or partial translation in Workflow orchestration",
    "Pending or partial translation in AI data security and protection",
    "Pending or partial translation in LLM evaluation and debugging (evals)"
  ],
  "step_cost": 3,
  "suggested_action": "Refine verifiable keywords or validate gaps with human review before proceeding."
}
```

| Field | Meaning |
| :--- | :--- |
| `status` | `APPROVED`, `REQUIRES_HITL`, or `NOISE_FAIL` |
| `indispensable_score` | Weighted score over indispensable requirements (`3.4/5`) |
| `critical_findings` | Up to `3` findings (partial translations, gaps, highlighted noise) |
| `step_cost` | Evaluation stages used, bounded by `MAX_DEPTH = 3` |
| `suggested_action` | Next step for the human reviewer |

### Same case, different rules

The criteria vocabulary lives in `rules.json`, so each call can bring its own. `examples/sample_case.grant.json` evaluated with the default rules and with `examples/rules.grant.json` gives different, fully reproducible verdicts:

| Rules file | `status` | `indispensable_score` |
| :--- | :--- | :--- |
| `rules.json` (default) | `APPROVED` | `4/4` |
| `examples/rules.grant.json` | `REQUIRES_HITL` | `3.6/4` |

```bash
python runner.py --case examples/sample_case.grant.json
python runner.py --case examples/sample_case.grant.json --rules examples/rules.grant.json
```

With the grant rules, `deterministic audit pipeline` and `api schema validation` are declared as *equivalences*, so they are reported as partial translations and routed to a human (`examples/sample_report.grant.json`):

```json
{
  "status": "REQUIRES_HITL",
  "indispensable_score": "3.6/4",
  "critical_findings": [
    "Pending or partial translation in Deterministic audit pipeline",
    "Pending or partial translation in API schema validation"
  ],
  "step_cost": 3,
  "suggested_action": "Refine verifiable keywords or validate gaps with human review before proceeding."
}
```

## How verdicts work

| Status | When |
| :--- | :--- |
| `NOISE_FAIL` | Indispensable score is below the lower threshold (default `50%`). |
| `APPROVED` | Score is at or above the upper threshold (default `75%`) with no gap and no partial translation. |
| `REQUIRES_HITL` | Everything else: scores in between, any gap or partial translation, or no indispensable requirement to score (`0/0`). |

Each requirement is classified in a fixed order: noise, prohibited equivalence, evidence check, then gap. Details are in [`criteria.md`](./criteria.md).

## Configurable rules (`rules.json`)

`rules.json` is the executable source of the evaluation rules. `criteria.md` documents the same defaults, and a unit test keeps both in sync.

| In `rules.json` (configurable) | Fixed in `runner.py` |
| :--- | :--- |
| `weights.IND_TRAD` (partial-translation weight) | `MAX_DEPTH = 3` (the file must declare `"max_depth": 3`) |
| `thresholds` (`noise_fail_below`, `approve_at_or_above`) | Classification order and verdict logic |
| `equivalences.valid` and `equivalences.prohibited` | Verified weight `IND_OK = 1.0`; gaps and noise score `0` |
| `noise_keywords` | Input validation, size limits, and output schema |

- **Select a file:** `--rules path/to/rules.json` (CLI) or `N3N_RULES=path/to/rules.json` (server).
- **`fail-closed` loading:** the file is read once at startup. Unknown or duplicate keys, wrong types, unnormalized entries, overlapping lists, inverted thresholds, `max_depth` other than `3`, a BOM, or a file above `64 KiB` abort startup with a clean error. There is no silent fallback to defaults.
- **Traceability:** `GET /health` and the startup log expose `rules_sha256`, so every verdict can be tied to the exact rules that produced it. Treat changes to `rules.json` like code changes: review them.
- **Matching:** `noise_keywords`, `prohibited`, and `valid` entries match the **whole requirement phrase** (case- and space-insensitive), not substrings. Entries must be written already normalized (lowercase, single spaces).
- **Encoding (Windows PowerShell 5.1):** `Set-Content -Encoding UTF8` writes a BOM, which is rejected. Use a UTF-8 editor or `[System.IO.File]::WriteAllText($path, $text, [System.Text.UTF8Encoding]::new($false))`.
- Clients cannot send rules through the API: `POST /evaluate` rejects unknown keys.

## API

### `GET /health`
Checks service health without side effects.

```json
{"status": "ok", "service": "n3n", "rules_sha256": "03ec6dc901fcbb06e0bd95124e9dbabc231268a5d7f2f9824b054b51237ec31f"}
```

### `POST /evaluate`
Evaluates a structured payload via `runner.py` with the active rules.
- Requires `Content-Type: application/json`.
- Maximum body size: `1 MiB` (`1,048,576` bytes).
- `fail-closed` validation: rejects unknown keys, invalid types, or invalid structures in root and requirement items before invoking the evaluator.
- Uniform error format: `{"error": {"code": "ERROR_CODE", "message": "Error description."}}`

```bash
# Linux / macOS
curl -X POST [http://127.0.0.1:8765/evaluate](http://127.0.0.1:8765/evaluate) -H "Content-Type: application/json" --data-binary @examples/sample_case.json
```

```powershell
# Windows PowerShell (use curl.exe: "curl" is an alias of Invoke-WebRequest)
curl.exe -X POST [http://127.0.0.1:8765/evaluate](http://127.0.0.1:8765/evaluate) -H "Content-Type: application/json" --data-binary "@examples/sample_case.json"
```

## Human-in-the-Loop (`HITL`) Oversight

1. **`fail-closed` validation:** Invalid JSON, oversized payloads, malformed structures, or invalid types are rejected before invoking `runner.py`.
2. **`HITL` gate:** Partial translations, verifiable gaps, or insufficient coverage return `REQUIRES_HITL` instead of automatic approval.
3. **Responsible decision:** The engine produces a deterministic verdict and suggested action, while final approval, document verification, and operational decisions remain with the human reviewer.

## Transparency, Governance & AI Footprint

- **Private AI governance protocol (Protocolo Azimut):** `n3n` was designed, structured, and audited under the author's AI governance protocol (`fail-closed` boundaries, deterministic execution, no fabricated evidence, and mandatory `HITL` review). For intellectual property protection and methodological integrity, the protocol's own source, internal rules, and documentation remain private.
- **Zero runtime token consumption:** At runtime (`app.py` and `runner.py`), `n3n` runs 100% deterministically on the Python standard library with zero LLM API calls (`0` tokens per evaluation).
- **Development assistance:** **Google Gemini** was used strictly as an assistive tool under human supervision (`HITL`) for auditing, test design, and documentation. A labelled estimate of that usage is kept in [Tests and Measurements](./docs/TESTS_AND_MEASUREMENTS.md); it is derived from a quota percentage, not from a metered token count.

## Known limitations

- Matching is by whole phrase, not by substring or synonym (see *Configurable rules*).
- A requirement's evidence must equal a declared evidence string after normalization, and the same evidence can support several requirements.
- `step_cost` reports the fixed three-stage bound, so it is always `3` today.
- Designed for local use; see *Scope and Security*.

## Project Structure

| Path | Role |
| :--- | :--- |
| `app.py` | Local HTTP server, web UI, input validation, and operational logging (`v1.1`) |
| `runner.py` | Deterministic evaluation engine, rules loader, and `validate_input` (`MAX_DEPTH = 3`) |
| `rules.json` | Default executable rules (weights, thresholds, equivalences, noise keywords) |
| `criteria.md` | Human-readable evaluation criteria (defaults kept in sync with `rules.json` by a test) |
| `examples/` | `sample_case.json` (`REQUIRES_HITL`), `sample_case.grant.json` (`APPROVED` / `REQUIRES_HITL`), and `sample_case.noise_fail.json` (`NOISE_FAIL`) with their expected reports |
| `tests/test_n3n.py` | Unit test suite (`unittest`) |
| `docs/` | `EXPLANATORY_GUIDE.md`, `ERRORS_AND_IMPROVEMENTS.md`, `TESTS_AND_MEASUREMENTS.md` |
| `.github/workflows/tests.yml` | CI: Ubuntu and Windows, Python `3.10` and `3.12` |
| `README.es.md`, `README.zh-CN.md` | Spanish and Simplified Chinese versions of this file |

## Tests

```bash
python -m unittest discover -s tests -v
```

The suite also checks that the committed example reports match the real engine output and that `criteria.md` defaults match `rules.json`.

## Scope and Security
Designed for local use and testing (`127.0.0.1`). Before exposing over a network or in production, add authentication, HTTPS, rate limiting, and prior human authorization.

## Author & Contact

Created and maintained by:

**Cristian Felipe Gonzalez Diaz**
*(Identified as **Cris-Diaz-EP** in technical and development contexts)*
- **GitHub:** [https://github.com/Cris-Diaz-EP](https://github.com/Cris-Diaz-EP)
- **LinkedIn:** [https://www.linkedin.com/in/cristian-gonzalez-diaz-azimut/](https://www.linkedin.com/in/cristian-gonzalez-diaz-azimut/)
- **Direct contact:** [azimut.protocol@proton.me](mailto:azimut.protocol@proton.me)

## License
Distributed under the [MIT](LICENSE) license.
