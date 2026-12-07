# ◬ n3n — Minimal Orchestration Testbed & Audit Standard

**n3n** es un banco de pruebas (*testbed*) minimalista y sin ruido para evaluar agentes de orquestación y auditar ofertas técnicas, separando evidencia verificable de relleno semántico, contradicciones o ambigüedades ("tapujos").

Es una propuesta y visión propia desarrollada desde cero para auditar flujos y criterios técnicos, sin copiar ni suplantar proyectos o marcas de terceros. Opera mediante una **pirámide acotada de 3 niveles** con corte obligatorio (`MAX_DEPTH = 3`) para evitar bucles infinitos, verborrea y consumo innecesario de recursos.

---

## Arquitectura en 3 Niveles

1. **Nivel 1 — Estándar (`criterios.md`):**
   Define las 5 leyes de ejecución, la taxonomía de clasificación y pesos (`IND_OK`, `IND_TRAD`, `IND_GAP`, `ADD_OK`, `ADD_GAP`, `NOISE`), el diccionario de tapujos/equivalencias y los umbrales de decisión (`APROBADO`, `REQUIERE_HITL`, `FALLO_RUIDO`).
2. **Nivel 2 — Motor (`runner.py` / API):**
   Cruza un caso de prueba o vacante contra el estándar definido en `criterios.md`, aplica reglas de integridad, verifica el límite de pasos y evalúa si corresponde activar revisión humana (`HITL`).
3. **Nivel 3 — Veredicto (`reporte.json`):**
   Entrega una salida breve de una sola pantalla con estado final, puntaje de indispensables, máximo 3 hallazgos críticos, costo en pasos y acción sugerida.

---

## Estructura del Repositorio

```text
n3n/
├── README.md
├── LICENSE
├── criterios.md
├── runner.py
└── ejemplos/
    └── reporte_ejemplo.json
```

---

## Reglas de Integridad y Alcance

* **Autoría y visión propia:** Diseño, reglas y criterios originales del autor; no constituye plagio ni vulnera derechos de autor de proyectos existentes.
* **Cero humo:** No infiere, completa ni infla capacidades o experiencia sin respaldo explícito.
* **Corte piramidal (`MAX_DEPTH = 3`):** Comprime información en cada nivel y detiene la ejecución obligatoriamente en el Nivel 3.
* **Separación de ruido:** Descarta relleno semántico o adjetivos genéricos sin evidencia técnica verificable.
* **Compuerta humana (`HITL`):** Pausa o marca revisión humana ante ambigüedades críticas o falta de evidencia.
* **Salida mínima:** Limita el veredicto a una pantalla con máximo 3 hallazgos críticos.

---

## Ejemplo de Salida (`reporte.json`)

```json
{
  "estado": "REQUIERE_HITL",
  "puntaje_indispensables": "7/8",
  "hallazgos_criticos": [
    "Brecha real en implementación de servidor MCP (JSON-RPC / stdio / SSE)",
    "Traducción pendiente en evaluación de LLMs y privacidad de datos",
    "Oferta incluye 8 requisitos adicionales sin impacto bloqueante"
  ],
  "costo_pasos": 3,
  "accion_sugerida": "Ajustar palabras clave verificables en el perfil antes o al momento de postular."
}
```

---

## Licencia

Este proyecto es una obra original distribuida bajo la **Licencia MIT**. Consulta el archivo `LICENSE` en la raíz del repositorio para revisar los términos completos de uso, modificación y distribución.
