# n3n

Motor de evaluacion determinista con interfaz web local y API HTTP ligera, con validacion fail-closed, trazabilidad segura y supervision humana (Human-in-the-Loop / HITL) en casos ambiguos.

## Requisitos
- Python 3.10 o superior (usa la biblioteca estandar de Python).
- Git (opcional, para clonar y actualizar el repositorio).

## Instalacion y ejecucion local

1. Clonar el repositorio:
   git clone https://github.com/Cris-Diaz-EP/n3n.git
   cd n3n

2. Iniciar la interfaz web y la API HTTP:
   python app.py
   Por defecto escucha en 127.0.0.1 en el puerto 8765 (http://127.0.0.1:8765).

## Endpoints

### GET /health
Verifica el estado del servicio sin efectos secundarios.

### POST /evaluar
Evalua una entrada estructurada segun criterios.md mediante runner.py.
- Requiere Content-Type: application/json.
- Limite maximo de cuerpo: 1 MB.
- Validacion fail-closed: rechaza claves desconocidas o estructuras invalidas en la raiz y en los requisitos.
- Respuesta de error uniforme:
  {"error": {"code": "CODIGO_DE_ERROR", "message": "Descripcion del error."}}

## Estructura del proyecto
- app.py: servidor HTTP local, interfaz web y validacion/observabilidad (v1.1).
- runner.py: motor determinista de evaluacion (MAX_DEPTH=3).
- criterios.md: criterios y reglas de evaluacion.
- tests/test_n3n.py: suite de 28 pruebas unitarias (unittest).
- DOCUMENTACION_MAESTRA_N3N.md: documentacion general de referencia.
- BITACORA_INTERNA_N3N.md: bitacora interna de fallos, arreglos y mejoras.

## Pruebas
python -m unittest discover -s tests -v

## Alcance y seguridad
Pensado para uso y pruebas locales (127.0.0.1). Antes de exponerlo en red o produccion, agrega autenticacion, HTTPS y rate limiting.
