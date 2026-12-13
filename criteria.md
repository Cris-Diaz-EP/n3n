# n3n Deterministic Evaluation Criteria

## 1. Execution Bound and Gate Principles
- `MAX_DEPTH = 3`: Three bounded stages (criteria validation, classification/metrics, and final verdict), bounding `step_cost`.
- **Fail-closed:** Malformed inputs, oversized payloads, unknown keys, or invalid types are rejected before evaluation.
- **HITL:** Ambiguous evidence, partial translations, or capability gaps route to `REQUIRES_HITL`; final decisions remain human.

## 2. Requirement Types and Weights
> The numbers in sections 2 and 3 are the **defaults** shipped in `rules.json`; `rules.json` is the executable source (see README). A unit test keeps both in sync.

- `indispensable` (default): `IND_OK` (`1.0`), `IND_TRAD` (`0.8`), `IND_GAP` (`0.0`).
- `additional`: `ADD_OK` (`0.2`), `ADD_GAP` (`0.0`).
- Note: `ADD_OK` (`0.2`) is reference-only and is not included in `indispensable_score` (only `IND_OK`, `IND_TRAD`, and `IND_GAP` are scored); only `IND_TRAD` is configurable in `rules.json`.
- `noise`: `NOISE` (`0.0`) for non-technical noise or unverified terms.

## 3. Verdicts and Thresholds
- `NOISE_FAIL`: Indispensable score percentage is below `50.0%`.
- `APPROVED`: Score percentage `>= 75.0%` with zero `IND_GAP` and zero `IND_TRAD`.
- `REQUIRES_HITL`: Intermediate or conditional cases requiring human validation, including cases with no indispensable requirements (`0/0`, score undefined).

## 4. Output Schema
- `status`, `indispensable_score`, `critical_findings` (max `3`), `step_cost` (`<= 3`), `suggested_action`.
