# n3n Deterministic Evaluation Criteria

## 1. Execution Bound and Gate Principles
- `MAX_DEPTH = 3`: Evaluation runs in three bounded stages (criteria validation, requirement classification and score calculation, and final synthesis/verdict), keeping `costo_pasos` bounded.
- **Fail-closed:** Malformed inputs, oversized payloads, unknown schema keys, or invalid field types are rejected before invoking the evaluation engine.
- **Human-in-the-Loop (`HITL`):** Ambiguous evidence, partial translations, or real capability gaps route to `REQUIERE_HITL` rather than automatic approval. Final operational decisions belong to a human reviewer.

## 2. Requirement Types and Weights
- `indispensable` (default): Core requirements scored via `IND_OK` (`1.0`), `IND_TRAD` (`0.8`), or `IND_GAP` (`0.0`).
- `adicional`: Optional/supplementary items scored via `ADD_OK` (`0.2`) or `ADD_GAP` (`0.0`).
- `ruido`: Non-technical noise or unverified terms scored via `NOISE` (`0.0`).

## 3. Verdicts and Thresholds
- `FALLO_RUIDO`: Indispensable score percentage is below `50.0%`.
- `APROBADO`: Indispensable score percentage is `75.0%` or higher with zero `IND_GAP` and zero `IND_TRAD`.
- `REQUIERE_HITL`: Intermediate or conditional cases requiring human validation.

## 4. Output Schema
- `estado`: `"APROBADO" | "REQUIERE_HITL" | "FALLO_RUIDO"`
- `puntaje_indispensables`: `"<score>/<total>"`
- `hallazgos_criticos`: List of up to `3` critical findings
- `costo_pasos`: Integer bounded by `MAX_DEPTH = 3`
- `accion_sugerida`: Recommended next step
