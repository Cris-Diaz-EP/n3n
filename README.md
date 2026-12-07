# ◬ n3n — Minimal Orchestration Testbed & Audit Standard

## 1. Autor
Obra original creada y mantenida por **Cristian Felipe González Díaz** (`Cris-Diaz-EP`). Es una propuesta y visión propia desarrollada desde cero para auditar flujos y criterios técnicos, sin copiar ni suplantar proyectos o marcas de terceros.

## 2. Proyecto
**n3n** es un banco de pruebas (*testbed*) minimalista y sin ruido para evaluar agentes de orquestación y auditar ofertas técnicas, separando evidencia verificable de relleno semántico, contradicciones o ambigüedades ("tapujos").

Opera mediante una **pirámide acotada de 3 niveles** con corte obligatorio (`MAX_DEPTH = 3`) para evitar bucles infinitos, verborrea y consumo innecesario de recursos. Incluye tanto ejecución por línea de comandos (`runner.py`) como un mini servidor web local con carátula piramidal (`app.py`) sin dependencias externas.

## 3. Contacto de proyecto
Puedes usar, estudiar y adaptar este proyecto libremente conforme a los términos de su licencia. Si tienes dudas, sugerencias o quieres colaborar, puedes escribirme a `azimut.protocol@proton.me` o abrir un *issue* en el repositorio.

## 4. Licencia
Este proyecto es una obra original distribuida bajo la **Licencia MIT**. Consulta el archivo `LICENSE` en la raíz del repositorio para revisar los términos completos de uso, modificación y distribución.

## 5. Fuente de verdad
El comportamiento determinista del sistema se rige estrictamente por **`criterios.md`**, documento normativo que define:
* Las 5 leyes de ejecución.
* La taxonomía de clasificación y pesos (`IND_OK`, `IND_TRAD`, `IND_GAP`, `ADD_OK`, `ADD_GAP`, `NOISE`).
* El diccionario de tapujos/equivalencias.
* Los umbrales de decisión (`APROBADO`, `REQUIERE_HITL`, `FALLO_RUIDO`).

## 6. Reglas de Integridad y Alcance
* **Autoría y visión propia:** Diseño, reglas y criterios originales del autor; no constituye plagio ni vulnera derechos de autor de proyectos existentes.
* **Cero humo:** No infiere, completa ni infla capacidades o experiencia sin respaldo explícito.
* **Corte piramidal (`MAX_DEPTH = 3`):** Comprime información en cada nivel y detiene la ejecución obligatoriamente en el Nivel 3.
* **Separación de ruido:** Descarta relleno semántico o adjetivos genéricos sin evidencia técnica verificable.
* **Compuerta humana (`HITL`):** Pausa o marca revisión humana ante ambigüedades críticas o falta de evidencia.
* **Salida mínima:** Limita el veredicto a una pantalla con máximo 3 hallazgos críticos.

---

## Arquitectura en 3 Niveles

1. **Nivel 1 — Estándar (`criterios.md`):**
   Define las reglas de evaluación, pesos, equivalencias y umbrales de decisión.
2. **Nivel 2 — Motor y Mini Servidor (`runner.py` / `app.py`):**
   Cruza un caso de prueba contra `criterios.md`, aplica reglas de integridad, verifica el límite de pasos (`MAX_DEPTH = 3`) y expone tanto ejecución CLI como interfaz web local en `http://127.0.0.1:8765`.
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
├── app.py
└── ejemplos/
    └── reporte_ejemplo.json
