[<- Back to README](../README.md) | [Previous: Errors and Improvements](./ERRORES_Y_MEJORAS.md)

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
| Latest verified local run | `3.313s` (`2026-12-11`, commit `1bc951f`) | `30` tests passed (`OK`); includes log stream flush/join and Windows loopback `413` socket abort handling |
| Prior verified local runs | `3.283s`, `2.834s`, and `2.800s` (`2026-12-10` to `2026-12-11`) | Prior local verifications (`30` tests, `OK`); full-suite wall-clock times rather than per-endpoint latency |
| Earlier historical snapshot | `48` tests in `0.042s` (prior baseline) | Historical reference prior to current `30`-test suite layout (`db085f6`, `2026-12-11`) |

## 3. Verification Criteria
- All `30` unit tests in `tests/test_n3n.py` must pass (`OK`).
- Invalid or oversized inputs (`> 1 MiB`, invalid JSON, unknown keys, invalid types) must fail closed without invoking the evaluator.
- All repository and documentation changes go through `HITL` validation.

---
[<- Back to README](../README.md) | [Previous: Errors and Improvements](./ERRORES_Y_MEJORAS.md)
