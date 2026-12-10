[<- Volver a la portada](../README.md) | [Siguiente: Errores y mejoras ->](./ERRORES_Y_MEJORAS.md)

# Guia explicativa: `n3n`

## 1. Proposito y alcance
`n3n` es un motor de evaluacion determinista con interfaz web local y API HTTP ligera, disenado para operar en entorno local (`127.0.0.1`, puerto `8765` por defecto) utilizando la biblioteca estandar de Python (3.10 o superior). Evalua entradas estructuradas contra `criterios.md` a traves de `runner.py` bajo un enfoque `fail-closed` y supervision humana (`HITL`).

## 2. Componentes principales
- `app.py` (v1.1): servidor HTTP local, interfaz web y capas de validacion de entrada y observabilidad.
- `runner.py`: motor determinista de evaluacion (`MAX_DEPTH=3`).
- `criterios.md`: definicion de criterios y reglas de evaluacion.
- `tests/test_n3n.py`: suite de pruebas unitarias basada en `unittest`.

## 3. Endpoints y reglas de operacion
- `GET /health`: verifica el estado del servicio sin efectos secundarios.
- `POST /evaluar`: evalua una entrada estructurada segun `criterios.md` mediante `runner.py`.
  - Requiere `Content-Type: application/json`.
  - Limite maximo de cuerpo: `1 MB`.
  - Validacion `fail-closed`: rechaza claves desconocidas o estructuras invalidas en la raiz y en los requisitos, devolviendo `{"error": {"code": "CODIGO_DE_ERROR", "message": "Descripcion del error."}}`.

## 4. Compuerta HITL y decision responsable
1. **Validacion `fail-closed`:** ante JSON invalido, contenido excesivo, estructura incorrecta o tipos no admitidos, la solicitud se rechaza sin invocar el motor.
2. **Compuerta `HITL`:** ante traducciones parciales, brechas verificables o cumplimiento insuficiente, el sistema puede devolver `REQUIERE_HITL` en lugar de aprobar automaticamente.
3. **Decision responsable:** la aprobacion, validacion documental y decision operativa corresponden a la persona responsable que revise el caso.

## 5. Ejemplo de uso local
```bash
git clone [https://github.com/Cris-Diaz-EP/n3n.git](https://github.com/Cris-Diaz-EP/n3n.git)
cd n3n
python app.py