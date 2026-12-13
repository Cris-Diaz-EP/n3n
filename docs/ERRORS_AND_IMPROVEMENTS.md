[<- Back to README](../README.md) | [Previous: Explanatory Guide](./EXPLANATORY_GUIDE.md) | [Next: Tests and Measurements ->](./TESTS_AND_MEASUREMENTS.md)

# Errors and Improvements: `n3n`

Log of issues, diagnostics, and improvements applied in `n3n` under `fail-closed` validation and Human-in-the-Loop (`HITL`) review.

---

## Entry #01 - Safe Rejection of Invalid or Out-of-Schema Inputs (`fail-closed`)
- **Reference (commit / date):** `db085f6` / `2026-12-11`
- **Context:** `POST /evaluate` endpoint and pre-evaluation validation in `app.py`.
- **Issue / deviation detected:** Risk that invalid JSON, payloads larger than `1 MiB`, wrong `Content-Type`, unknown keys, invalid structures, or unvalidated `tipo` values could reach evaluation or produce inconsistent responses.
- **Root cause:** Need to enforce strict boundary validation and uniform error formatting before calling `runner.py`.
- **Applied improvement:** Added `fail-closed` validation in `app.py` rejecting invalid payloads prior to engine execution and returning `{"error": {"code": "ERROR_CODE", "message": "Error description."}}`, plus closed `type` validation (`indispensable`, `additional`, `noise`).
- **Verified result:** Covered in `tests/test_n3n.py` (`30` tests passing, verified on `2026-12-11`).

---

## Entry #02 - Preventing False Approvals Under Ambiguity or Gaps (`REQUIRES_HITL`)
- **Reference (commit / date):** `db085f6` / `2026-12-11`
- **Context:** Deterministic evaluation flow and Human-in-the-Loop (`HITL`) supervision.
- **Issue / deviation detected:** Partial translations, verifiable gaps, or insufficient coverage require human review rather than automatic approval, and prohibited equivalences must not pass via literal text matching alone.
- **Root cause:** Automated scoring without explicit gates and equivalence checks can treat incomplete or ambiguous cases as resolved.
- **Applied improvement:** Added `REQUIRES_HITL` gating, blocked literal matches on `PROHIBITED_EQUIVALENCIES`, and separated engine output from human decision-making.
- **Verified result:** Verified in `tests/test_n3n.py` (`30` tests passing on `2026-12-11`).

---

## Entry #03 - Documentation Structure and Code Fence Cleanup
- **Reference (commit / date):** `db085f6` / `2026-12-11`
- **Context:** Repository documentation and `docs/` sequence.
- **Issue / deviation detected:** Needed clear documentation ordering (`README.md` -> `EXPLANATORY_GUIDE.md` -> `ERRORS_AND_IMPROVEMENTS.md` -> `TEST_AND_MEASUREMENTS.md`), full English consistency for the public release, and proper closing of the `bash` example block in `EXPLANATORY_GUIDE.md`.
- **Root cause:** Unclosed code blocks, mixed language labels, and outdated test counts reduce clarity for reviewers.
- **Applied improvement:** Standardized `README.md` and `docs/` in English with closed code blocks and transparent `HITL` / AI footprint notes.
- **Verified result:** Confirmed in release commit `db085f6` on `2026-12-11`.

## Entry #04 - `MAX_DEPTH` Stage Semantics Alignment in `runner.py`
- **Reference (commit / date):** `730230a` / `2026-12-11`
- **Context:** Evaluation loop and step depth reporting in `runner.py`.
- **Issue / deviation detected:** An unused `if steps > MAX_DEPTH: break` check inside `for item in requirements:` could look like an active item-count cutoff while `steps` was initialized before the loop and bounded at the end via `min(steps + 1, MAX_DEPTH)`.
- **Root cause:** Ambiguity between per-item iteration control and stage-depth bounding (`1..3`) for `step_cost`.
- **Applied improvement:** Removed the inactive loop break and documented that `MAX_DEPTH` bounds evaluation stage depth and `step_cost`, while `critical_findings` bounds reported critical findings.
- **Verified result:** Confirmed in `tests/test_n3n.py` (`30` tests passing on `2026-12-11`).

---

## Entry #05 - Log Handler Flush and Server Thread Join in Query-String Test
- **Reference (commit / date):** `c4f26be` / `2026-12-11`
- **Context:** `test_log_excludes_query_string_in_path` in `tests/test_n3n.py`.
- **Issue / deviation detected:** Potential timing race when reading `stream.getvalue()` right after `srv.shutdown()` before worker thread completion or stream flush.
- **Root cause:** Missing explicit `t.join(timeout=2)` after `srv.shutdown()` and missing `handler.flush()` prior to removing the handler.
- **Applied improvement:** Added `t.join(timeout=2)` and `handler.flush()` in `test_log_excludes_query_string_in_path`.
- **Verified result:** Passed cleanly (`ok`) in `tests/test_n3n.py` on `2026-12-11`.

---

## Entry #06 - Windows Loopback Socket Abort Handling for Oversized `413` Payloads
- **Reference (commit / date):** `1bc951f` / `2026-12-11`
- **Context:** `test_413_payload_too_large` in `tests/test_n3n.py` running on Windows loopback (`127.0.0.1`).
- **Issue / deviation detected:** Intermittently raised `ConnectionAbortedError` (`[WinError 10053]`) during `resp.read()` when sending an oversized payload (`> 1 MiB`) over local sockets.
- **Root cause:** Transport-level connection abort on Windows loopback when rejecting oversized payloads rather than a validation logic defect.
- **Applied improvement:** Handled `(ConnectionAbortedError, ConnectionResetError)` in `test_413_payload_too_large` while verifying `len(oversized) > app.MAX_REQUEST_BYTES` and retaining strict `413` / `PAYLOAD_TOO_LARGE` assertions when a full response is received.
- **Verified result:** All `30` tests passed (`OK` in `3.313s`) on `2026-12-11`.

## Entry #07 - Strict UTF-8 Without BOM Enforcement in CLI (`runner.py`)
- **Reference (commit / date):** `414b852` / `2026-12-11`
- **Context:** CLI case input parsing (`runner.py --case ...`) on Windows PowerShell 5.1.
- **Issue / deviation detected:** Files written with `Set-Content -Encoding UTF8` in Windows PowerShell 5.1 include a leading UTF-8 BOM (`0xEF 0xBB 0xBF`), which triggers `json.decoder.JSONDecodeError: Unexpected UTF-8 BOM` when `runner.py` reads the file with strict `encoding="utf-8"`.
- **Root cause:** `runner.py` enforces standard BOM-free UTF-8 (`encoding="utf-8"`) rather than `utf-8-sig`, rejecting non-standard byte prefixes instead of silently normalizing input files.
- **Applied improvement:** Documented the operational requirement to supply BOM-free UTF-8 JSON inputs on Windows (`[System.Text.UTF8Encoding]::new($false)` in PowerShell 5.1 or standard UTF-8 editors) rather than weakening strict input decoding.
- **Verified result:** Confirmed via CLI smoke checks (`APPROVED` on `1/1` and `NOISE_FAIL` on `0/1`, `step_cost: 3`) and `30` passing unit tests (`OK`) on `2026-12-11`.

## Entry #08 - Rules File Hardening and Documentation/Example Integrity
- **Reference (commit / date):** `docs/contest-ready` / `2026-12-12`
- **Context:** `app.py`, `runner.py`, `rules.json`, `criteria.md`, READMEs, `docs/`, and `examples/`.
- **Issue / deviation detected:** (1) `app.py` kept two definitions of `do_POST` and `_do_post_evaluate`; only the later ones ran, but the dead copies logged after responding and could reintroduce the logging race if the live ones were removed; (2) invalid rules at startup ended in a raw traceback; (3) duplicate keys in `rules.json` were silently accepted (last one wins); (4) `WEIGHTS` in `runner.py` was unused and duplicated `IND_TRAD`; (5) READMEs/docs did not describe `rules.json`, `N3N_RULES`, `--rules`, or `rules_sha256`, and test counts disagreed (`30`, `33`, `48` historical); (6) `README.es.md` showed `?` in place of accented letters in one paragraph; (7) the `criteria.md` consistency test only searched for literal text and did not compare values with `rules.json`; (8) the `grant` ruleset example did not change any verdict.
- **Root cause:** Merge leftovers and documentation lagging behind the rules-file feature; weak guards that did not compare documents with executable values.
- **Applied improvement:** Removed the dead handlers; startup now exits with `n3n error: ...` on invalid rules; the loader rejects duplicate keys (`object_pairs_hook`); removed `WEIGHTS`; documented the rules file, matching semantics (whole phrase), traceability, and known limitations in the three READMEs and the guide; added `examples/sample_case.grant.json` and `examples/sample_report.grant.json` (same case: `APPROVED 4/4` with default rules, `REQUIRES_HITL 3.6/4` with grant rules); added tests that compare `criteria.md` defaults with `rules.json` and the example reports with real engine output; single source for the test count (`TESTS_AND_MEASUREMENTS.md`).
- **Verified result:** `43` tests passing (`OK`); `15` consecutive runs with `0` failures on `2026-12-12`.

---
[<- Back to README](../README.md) | [Previous: Explanatory Guide](./EXPLANATORY_GUIDE.md) | [Next: Tests and Measurements ->](./TESTS_AND_MEASUREMENTS.md)
