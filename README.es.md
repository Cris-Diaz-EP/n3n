# n3n — Guía Explicativa

[![Unit Tests](https://github.com/Cris-Diaz-EP/n3n/actions/workflows/tests.yml/badge.svg)](https://github.com/Cris-Diaz-EP/n3n/actions/workflows/tests.yml)
[![License: MIT](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE)
![Python 3.10+](https://img.shields.io/badge/python-3.10%2B-blue)

🌐 *Idiomas:* [English](README.md) | [Español](README.es.md) | [简体中文](README.zh-CN.md)

Motor de evaluación determinista con interfaz web local y API HTTP ligera, diseñado con validación *fail-closed*, registro operativo seguro y supervisión *Human-in-the-Loop* (`HITL`) para casos ambiguos.

> **Documentación del repositorio (en orden):**
> 1. [Guía Explicativa](./docs/EXPLANATORY_GUIDE.md)
> 2. [Errores y Mejoras](./docs/ERRORS_AND_IMPROVEMENTS.md)
> 3. [Pruebas y Mediciones](./docs/TESTS_AND_MEASUREMENTS.md)

## Propósito y ejemplo

`n3n` evalúa evidencia declarada frente a requisitos técnicos estructurados bajo límites deterministas estrictos (`MAX_DEPTH = 3`), rechazando cargas malformadas antes de puntuar (*fail-closed*) y derivando traducciones parciales o brechas ambiguas a supervisión humana (`HITL`).

Ejecuta el caso de ejemplo incluido (`examples/sample_case.json`):

```bash
python runner.py --case examples/sample_case.json --criteria criteria.md
```


Salida verificada (`examples/sample_report.json`): `status = REQUIRES_HITL`, `indispensable_score = 3.4/5`, `step_cost = 3`.

## Requisitos
- Python 3.10 o superior (utiliza únicamente la biblioteca estándar de Python).
- Git (opcional, para clonar y actualizar el repositorio).

## Instalación y ejecución local

1. Clonar el repositorio:
   ```bash
   git clone https://github.com/Cris-Diaz-EP/n3n.git
   cd n3n
   ```

2. Iniciar la interfaz web y la API HTTP:
   ```bash
   python app.py
   ```
   Por defecto escucha en `127.0.0.1` puerto `8765` (`http://127.0.0.1:8765`).

## Endpoints

### `GET /health`
Verifica el estado del servicio sin efectos secundarios.

### `POST /evaluate`
Evalúa un *payload* estructurado frente a `criteria.md` mediante `runner.py`.
- Requiere `Content-Type: application/json`.
- Tamaño máximo del cuerpo: `1 MiB` (`1,048,576` bytes).
- Validación *fail-closed*: rechaza claves desconocidas, tipos inválidos o estructuras malformadas en la raíz y en los elementos de requisitos antes de invocar el evaluador.
- Formato uniforme de error:
  ```json
  {"error": {"code": "ERROR_CODE", "message": "Error description."}}
  ```

## Supervisión *Human-in-the-Loop* (`HITL`)

1. **Validación *fail-closed*:** JSON inválido, *payloads* que exceden el límite, estructuras malformadas o tipos incorrectos se rechazan antes de invocar `runner.py`.
2. **Compuerta `HITL`:** Traducciones parciales, brechas verificables o cobertura insuficiente pueden devolver `REQUIRES_HITL` en lugar de una aprobación automática.
3. **Decisión responsable:** El motor entrega un veredicto determinista y una acción sugerida, mientras que la aprobación final, verificación documental y decisiones operativas corresponden a la persona revisora.

## Transparencia, gobernanza y huella de IA

- **Protocolo privado de gobernanza de IA:** `n3n` fue diseñado, estructurado y auditado bajo el protocolo privado de gobernanza de IA del autor (límites *fail-closed*, ejecución determinista, cero evidencia inventada y revisión `HITL` obligatoria). Por resguardo de propiedad intelectual e integridad metodológica, el código fuente, reglas internas y documentación de dicho protocolo permanecen estrictamente privados.
- **Consumo cero de tokens en ejecución:** En tiempo de ejecución (`app.py` y `runner.py`), `n3n` opera de forma 100% determinista sobre la biblioteca estándar de Python sin llamadas a API de LLM (`0` tokens por evaluación).
- **Asistencia de desarrollo y huella estimada:** Durante tareas de auditoría, diseño de pruebas y documentación, **Google Gemini (plan Google AI Plus, ventana de contexto de 128k)** se empleó estrictamente como herramienta de apoyo bajo supervisión humana (`HITL`).
  - *Huella estimada de desarrollo:* `~79,360` tokens estimados a lo largo de `~2.1` horas de auditoría activa, pruebas y revisión de versión (`~1` hora de sesión previa + `63` minutos posteriores al reinicio de `03:43` a `04:46` el `2026-12-11`, aproximado a partir de ~62% de uso acumulado de cuota de sesión —`40%` base + `22%` adicional de verificación y documentación, incluyendo `50%` en la ventana posterior al reinicio—, donde el panel de la plataforma reporta porcentaje de cuota en lugar de conteos exactos de tokens de API; `0` tokens de LLM en tiempo de ejecución durante la evaluación determinista).

## Estructura del proyecto
- `README.md`: Resumen ejecutivo en inglés y enlaces ordenados a `docs/`.
- `README.es.md`: Guía explicativa en español.
- `README.zh-CN.md`: Guía explicativa en chino simplificado.
- `docs/EXPLANATORY_GUIDE.md`: Guía de uso, arquitectura y compuerta `HITL`.
- `docs/ERRORS_AND_IMPROVEMENTS.md`: Registro de incidencias, causas raíz y mejoras aplicadas.
- `docs/TESTS_AND_MEASUREMENTS.md`: Ejecución de pruebas unitarias y mediciones registradas.
- `app.py`: Servidor HTTP local, interfaz web, validación de entrada y logging operativo (`v1.1`).
- `runner.py`: Motor de evaluación determinista (`MAX_DEPTH = 3`).
- `criteria.md`: Reglas y criterios de evaluación.
- `examples/sample_report.json`: Ejemplo de reporte de evaluación generado.
- `tests/test_n3n.py`: Suite de pruebas unitarias (`43` pruebas con `unittest`).

## Pruebas
```bash
python -m unittest discover -s tests -v
```


## Sobre `criteria.md`
`criteria.md` documenta las reglas de evaluaci?n (pesos, umbrales, veredictos). Los valores est?n implementados en `runner.py`; editar solo `criteria.md` no cambia los resultados (el motor ?nicamente verifica que declare `MAX_DEPTH = 3`).

## Alcance y seguridad
Diseñado para uso y pruebas locales (`127.0.0.1`). Antes de exponerlo en red o en producción, incorpora autenticación, HTTPS, limitación de tasa y autorización humana previa.

## Autor y contacto

Creado y mantenido por:

**Cristian Felipe Gonzalez Diaz**
*(Identificado como **Cris-Diaz-EP** en entornos técnicos y de desarrollo)*

- **GitHub:** [@Cris-Diaz-EP](https://github.com/Cris-Diaz-EP)
- **LinkedIn:** [Cristian Felipe Gonzalez Diaz](https://www.linkedin.com/in/cristian-gonzalez-diaz-azimut/)
- **Contacto directo:** [azimut.protocol@proton.me](mailto:azimut.protocol@proton.me)

## Licencia
Distribuido bajo licencia [MIT](LICENSE).

