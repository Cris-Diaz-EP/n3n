[<- Back to README](../README.md) | [Previous: Errors and Improvements](./ERRORS_AND_IMPROVEMENTS.md)

# Tests and Measurements: `n3n`

Record of unit test execution and available measurements for `n3n`.

## 1. Unit Test Execution
- **Suite:** `tests/test_n3n.py` (`30` unit tests via `unittest`).
- **Command:**
  ```bash
  python -m unittest discover -s tests -v
  ```

## 2. Recorded Measurements
| Metric / Snapshot | Recorded Value | Notes |
| :--- | :--- | :--- |
| Current repository test suite | `30` unit tests (`tests/test_n3n.py`) | Passed (`OK`) via `python -m unittest discover -s tests -v` |
| Latest verified local run | `3.323s` (`2026-12-11`, commit `306d988`) | `30` tests passed (`OK`) during end-to-end check (`py_compile`, CLI `--help`, full suite, clean working tree) |
| Prior verified local runs | `3.313s`, `3.283s`, `2.834s`, and `2.800s` (`2026-12-10` to `2026-12-11`) | Prior local verifications (`30` tests, `OK`); full-suite wall-clock times rather than per-endpoint latency |
| Repeated stability checks (`414b852`) | `3.291s`, `3.330s`, `3.341s`, `3.344s` (`2026-12-11`) | Repeated local `30`-test runs (`OK`) plus direct CLI checks (`APROBADO` `1/1` and `FALLO_RUIDO` `0/1`, `costo_pasos: 3`, BOM-free UTF-8) |
| Earlier historical snapshot | `48` tests in `0.042s` (prior baseline) | Historical reference prior to current `30`-test suite layout (`db085f6`, `2026-12-11`) |

## Token & Review Footprint Estimate (`~62%` Cumulative Quota)
- **Prior baseline (`04:10`):** `~40%` cumulative session quota usage (`~51,200` tokens across `~1.5` hours).
- **Updated cumulative estimate (`+22%` session quota -> `~62%` total, `04:46`):** `~79,360` tokens across `~2.1` hours of active audit, end-to-end testing, and transparent documentation (`0` runtime LLM tokens during deterministic evaluation).

## 3. Verification Criteria
- All `30` unit tests in `tests/test_n3n.py` must pass (`OK`).
- Invalid or oversized inputs (`> 1 MiB`, invalid JSON, unknown keys, invalid types) must fail closed without invoking the evaluator.
- All repository and documentation changes go through `HITL` validation.

---
[<- Back to README](../README.md) | [Previous: Errors and Improvements](./ERRORS_AND_IMPROVEMENTS.md)
