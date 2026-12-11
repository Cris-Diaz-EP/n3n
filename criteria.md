# n3n Deterministic Evaluation Criteria

## 1. Execution Bound and Gate Principles
- `MAX_DEPTH = 3`: Three bounded stages (criteria validation, classification/metrics, and final verdict), bounding `costo_pasos`.
- **Fail-closed:** Malformed inputs, oversized payloads, unknown keys, or invalid types are rejected before evaluation.
- **HITL:** Ambiguous evidence, partial translations, or capability gaps route to `REQUIERE_HITL`; final decisions remain human.

## 2. Requirement Types and Weights
- `indispensable` (default): `IND_OK` (`1.0`), `IND_TRAD` (`0.8`), `IND_GAP` (`0.0`).
- `adicional`: `ADD_OK` (`0.2`), `ADD_GAP` (`0.0`).
- `ruido`: `NOISE` (`0.0`) for non-technical noise or unverified terms.

## 3. Verdicts and Thresholds
- `FALLO_RUIDO`: Indispensable score percentage is below `50.0%`.
- `APROBADO`: Score percentage `>= 75.0%` with zero `IND_GAP` and zero `IND_TRAD`.
- `REQUIERE_HITL`: Intermediate or conditional cases requiring human validation.

## 4. Output Schema
- `estado`, `puntaje_indispensables`, `hallazgos_criticos` (max `3`), `costo_pasos` (`<= 3`), `accion_sugerida`.
