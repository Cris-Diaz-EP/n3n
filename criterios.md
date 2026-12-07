# ESTÁNDAR DE ORQUESTACIÓN Y AUDITORÍA n3n (v1.0)

## 1. Propósito y Alcance
Evaluar agentes de orquestación y analizar ofertas técnicas separando evidencia verificable de relleno semántico. Queda fuera de alcance generar contenido inventado, completar vacíos sin respaldo o extender el análisis más allá de 3 niveles de profundidad.

---

## 2. Las 5 Leyes de Ejecución (Inquebrantables)

1. **Ley de Evidencia Cero Humo:** Todo requisito marcado como cumplido debe tener respaldo explícito en el perfil o código bajo prueba. Si no existe evidencia, se clasifica como `BRECHA_REAL` o `TRADUCCION_PENDIENTE`. Nunca se infiere ni se inventa.
2. **Ley de Corte Piramidal (`MAX_DEPTH = 3`):** El flujo comprime información en cada nivel (Captura -> Clasificación -> Veredicto). Está prohibida la recursión infinita o re-evaluación circular. Al llegar al Nivel 3, la ejecución se detiene obligatoriamente.
3. **Ley de Separación de Ruido:** Se descartan adjetivos subjetivos y competencias blandas genéricas ("proactivo", "pasión", "entorno dinámico") del cálculo de puntaje técnico. Solo puntúan capacidades observables y verificables.
4. **Ley de Compuerta Humana (`HITL`):** Si un requisito presenta ambigüedad crítica o requiere validar experiencia no documentada, el flujo no decide por su cuenta: emite estado `REQUIERE_HITL` y pausa la recomendación.
5. **Ley de Salida Mínima:** El veredicto final no puede superar los 3 hallazgos críticos ni exceder una pantalla de lectura. Si el agente evaluado genera verborrea fuera de esquema, falla la auditoría (`FALLO_RUIDO`).

---

## 3. Taxonomía de Clasificación y Pesos

| Categoría | Código | Peso en Puntaje | Criterio de Asignación |
| :--- | :--- | :--- | :--- |
| **Indispensable Verificado** | `IND_OK` | `1.0` | Requisito obligatorio con evidencia directa en el perfil/sistema. |
| **Indispensable por Traducción** | `IND_TRAD` | `0.8` | Requisito obligatorio cubierto en la práctica, pero nombrado con otro término técnico. |
| **Indispensable Faltante** | `IND_GAP` | `0.0` | Requisito obligatorio sin evidencia real (ej. protocolo o stack específico no usado). |
| **Deseable / Adicional** | `ADD_OK` / `ADD_GAP` | `0.2` / `0.0` | Suma para desempate; nunca bloquea una postulación ni invalida un agente. |
| **Ruido / Tapujo de Oferta** | `NOISE` | `N/A` | Términos inflados, contradicciones del aviso o relleno no evaluable automáticamente. |

---

## 4. Diccionario de Tapujos y Equivalencias (Control de Sesgo)

* **Traducción válida:**
  * *Orquestación modular de Skills / flujos con validación* -> equivale parcialmente a `Diseño de sistemas agénticos` y `Workflow orchestration`.
  * *Enmascaramiento local de datos + reglas de bloqueo* -> equivale a `Seguridad y protección de datos en IA`.
  * *Pruebas de estrés, control de fallos y bitácoras de salida* -> equivale a `Evaluación y depuración de LLMs (Evals)`.
* **Equivalencia prohibida (Falso positivo):**
  * *Orquestación de Skills* **NO equivale** a `Implementación de servidor MCP` (requiere protocolo JSON-RPC/stdio/SSE explícito).
  * *Uso de Markdown estructurado* **NO equivale** a `Bases de datos vectoriales / RAG` (requiere embeddings y recuperación semántica).

---

## 5. Umbrales de Decisión y Contrato de Salida

### Reglas de Corte (Stop Conditions)
* **`APROBADO`:** Cumplimiento >= 75% en requisitos indispensables y 0 violaciones a las Leyes de Ejecución.
* **`REQUIERE_HITL`:** Cumplimiento entre 50% y 74%, o presencia de `IND_TRAD` que exige ajuste manual de palabras clave antes de avanzar.
* **`FALLO_RUIDO`:** Violación de límite de pasos, invención de datos o cumplimiento < 50%.

### Esquema Obligatorio de Salida (Nivel 3)
```json
{
  "estado": "APROBADO | REQUIERE_HITL | FALLO_RUIDO",
  "puntaje_indispensables": "X/Y",
  "hallazgos_criticos": [
    "Máximo 3 ítems concretos (brechas reales o traducciones pendientes)"
  ],
  "costo_pasos": 0,
  "accion_sugerida": "Una sola frase directa de cierre"
}
```
