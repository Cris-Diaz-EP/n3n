[<- Back to README](../README.md) | [Previous: Explanatory Guide](./GUIA_EXPLICATIVA.md) | [Next: Tests and Measurements ->](./PRUEBAS_Y_MEDICIONES.md)

# Errors and Improvements: `n3n`

Log of issues, diagnostics, and improvements applied in `n3n` under `fail-closed` validation and Human-in-the-Loop (`HITL`) review.

---

## Entry #01 - Safe Rejection of Invalid or Out-of-Schema Inputs (`fail-closed`)
- **Reference (commit / date):** `db085f6` / `2026-12-11`
- **Context:** `POST /evaluar` endpoint and pre-evaluation validation in `app.py`.
- **Issue / deviation detected:** Risk that invalid JSON, payloads larger than `1 MiB`, wrong `Content-Type`, unknown keys, invalid structures, or unvalidated `tipo` values could reach evaluation or produce inconsistent responses.
- **Root cause:** Need to enforce strict boundary validation and uniform error formatting before calling `runner.py`.
- **Applied improvement:** Added `fail-closed` validation in `app.py` rejecting invalid payloads prior to engine execution and returning `{"error": {"code": "ERROR_CODE", "message": "Error description."}}`, plus closed `tipo` validation (`indispensable`, `adicional`, `ruido`).
- **Verified result:** Covered in `tests/test_n3n.py` (`30` tests passing, verified on `2026-12-11`).

---

## Entry #02 - Preventing False Approvals Under Ambiguity or Gaps (`REQUIERE_HITL`)
- **Reference (commit / date):** `db085f6` / `2026-12-11`
- **Context:** Deterministic evaluation flow and Human-in-the-Loop (`HITL`) supervision.
- **Issue / deviation detected:** Partial translations, verifiable gaps, or insufficient coverage require human review rather than automatic approval, and prohibited equivalences must not pass via literal text matching alone.
- **Root cause:** Automated scoring without explicit gates and equivalence checks can treat incomplete or ambiguous cases as resolved.
- **Applied improvement:** Added `REQUIERE_HITL` gating, blocked literal matches on `EQUIVALENCIAS_PROHIBIDAS`, and separated engine output from human decision-making.
- **Verified result:** Verified in `tests/test_n3n.py` (`30` tests passing on `2026-12-11`).

---

## Entry #03 - Documentation Structure and Code Fence Cleanup
- **Reference (commit / date):** `db085f6` / `2026-12-11`
- **Context:** Repository documentation and `docs/` sequence.
- **Issue / deviation detected:** Needed clear documentation ordering (`README.md` -> `GUIA_EXPLICATIVA.md` -> `ERRORES_Y_MEJORAS.md` -> `PRUEBAS_Y_MEDICIONES.md`), full English consistency for the public release, and proper closing of the `bash` example block in `GUIA_EXPLICATIVA.md`.
- **Root cause:** Unclosed code blocks, mixed language labels, and outdated test counts reduce clarity for reviewers.
- **Applied improvement:** Standardized `README.md` and `docs/` in English with closed code blocks and transparent `HITL` / AI footprint notes.
- **Verified result:** Confirmed in release commit `db085f6` on `2026-12-11`.

---
[<- Back to README](../README.md) | [Previous: Explanatory Guide](./GUIA_EXPLICATIVA.md) | [Next: Tests and Measurements ->](./PRUEBAS_Y_MEDICIONES.md)
