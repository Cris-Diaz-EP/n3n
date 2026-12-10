[<- Volver a la portada](../README.md) | [Anterior: Errores y mejoras](./ERRORES_Y_MEJORAS.md)

# Pruebas y mediciones: `n3n`

Registro de ejecucion de pruebas unitarias y mediciones disponibles de `n3n`.

## 1. Ejecucion de pruebas unitarias
- **Suite:** `tests/test_n3n.py` (`30` pruebas unitarias con `unittest`).
- **Comando:**
  ```bash
  python -m unittest discover -s tests -v
  ```

## 2. Mediciones registradas
| Concepto / Corte | Valor registrado | Observacion |
| :--- | :--- | :--- |
| Suite de pruebas del repositorio | 30 pruebas unitarias (`tests/test_n3n.py`) | Ejecutadas sin fallos (`OK`) mediante `python -m unittest discover -s tests -v` |
| Tiempo de ejecucion local verificado | `2.800s` (10-12-2026) | Incluye pruebas de aislamiento HTTP, validacion estructural, regresion y no filtracion de logs |
| Corte previo de referencia | 48 pruebas en `0.042s` `[POR_COMPLETAR_HITL]` | Dato historico previo; la suite vigente del repositorio consta de 30 pruebas unitarias |

## 3. Criterios de verificacion
- Todas las pruebas unitarias en `tests/test_n3n.py` deben ejecutarse sin fallos (`OK`).
- Los casos de entrada invalida o fuera de limite (`> 1 MB`, JSON invalido, claves desconocidas, tipos invalidos) deben rechazarse de forma `fail-closed` sin invocar el motor.
- Todo cambio en el repositorio o documentacion pasa por validacion **HITL**.

---
[<- Volver a la portada](../README.md) | [Anterior: Errores y mejoras](./ERRORES_Y_MEJORAS.md)