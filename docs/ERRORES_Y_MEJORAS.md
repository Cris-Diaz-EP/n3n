[<- Volver a la portada](../README.md) | [Anterior: Guia explicativa](./GUIA_EXPLICATIVA.md) | [Siguiente: Pruebas y mediciones ->](./PRUEBAS_Y_MEDICIONES.md)

# Errores y mejoras: `n3n`

Registro de incidencias, ajustes y mejoras aplicadas en `n3n` bajo criterio `fail-closed` y validacion humana (`HITL`).

---

## Registro #01 - Rechazo seguro de entradas invalidas o fuera de esquema (`fail-closed`)
- **Referencia (commit / fecha):** `[POR_COMPLETAR_HITL]`
- **Contexto:** Endpoint `POST /evaluar` y validacion previa a `runner.py`.
- **Error / desviacion detectada:** Posibilidad de que entradas con JSON invalido, tamano superior a `1 MB`, `Content-Type` incorrecto, claves desconocidas o estructuras/tipos invalidos llegaran a evaluarse o generaran respuestas inconsistentes.
- **Diagnostico:** Necesidad de bloquear en la frontera de entrada y devolver un formato de error uniforme antes de invocar el motor.
- **Mejora aplicada:** Validacion `fail-closed` en `app.py` con rechazo previo a la invocacion del motor y respuesta uniforme `{"error": {"code": "CODIGO_DE_ERROR", "message": "Descripcion del error."}}`.
- **Resultado verificado:** Verificado mediante suite de pruebas (`tests/test_n3n.py`) `[POR_COMPLETAR_HITL: confirmar commit/fecha exactos]`.

---

## Registro #02 - Prevencion de falsos aprobados ante ambiguedad o brechas (`REQUIERE_HITL`)
- **Referencia (commit / fecha):** `[POR_COMPLETAR_HITL]`
- **Contexto:** Flujo de evaluacion determinista y supervision humana (`HITL`).
- **Error / desviacion detectada:** Casos con traducciones parciales, brechas verificables o cumplimiento insuficiente requieren revision humana en lugar de aprobacion automatica.
- **Diagnostico:** La automatizacion sin compuerta explicita puede tratar casos incompletos o ambiguos como resueltos.
- **Mejora aplicada:** Incorporacion del estado `REQUIERE_HITL` y separacion explicita entre el veredicto/recomendacion del motor y la decision responsable de la persona revisora.
- **Resultado verificado:** `[POR_COMPLETAR_HITL: indicar evidencia o caso probado]`.

---

## Registro #03 - Estandarizacion documental y limpieza de rutas locales
- **Referencia (commit / fecha):** `[POR_COMPLETAR_HITL]`
- **Contexto:** Documentacion tecnica y entregables de `n3n`.
- **Error / desviacion detectada:** Necesidad de ordenar la documentacion en una secuencia clara (`README.md` -> `Guia explicativa` -> `Errores y mejoras` -> `Pruebas y mediciones`) y evitar rutas locales de equipo.
- **Diagnostico:** Concentrar todo en un solo archivo o mantener rutas locales dificulta la lectura estructurada y la portabilidad.
- **Mejora aplicada:** Organizacion de la documentacion en `README.md` y la carpeta `docs/` siguiendo el orden definido por el autor.
- **Resultado verificado:** `[POR_COMPLETAR_HITL: validar tras commit docs:]`.

---
[<- Volver a la portada](../README.md) | [Anterior: Guia explicativa](./GUIA_EXPLICATIVA.md) | [Siguiente: Pruebas y mediciones ->](./PRUEBAS_Y_MEDICIONES.md)