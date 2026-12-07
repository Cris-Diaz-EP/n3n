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

## Supervision Humana (Human-in-the-Loop / HITL)

A diferencia de los flujos automatizados que completan vacios por suposicion, n3n incorpora una compuerta HITL obligatoria integrada con su validacion fail-closed:

- Bloqueo ante ambiguedad: si una entrada tiene criterios incompletos, datos ausentes o margen de interpretacion, el motor detiene el cierre automatico y marca los puntos que requieren revision humana.
- Trazabilidad segura: cada evaluacion registra su identificador (request_id) y estado sin exponer payloads ni datos sensibles.
- Criterio humano al mando: el motor ordena y verifica bajo reglas deterministas (MAX_DEPTH=3), manteniendo la aprobacion critica y la vision final en manos del responsable humano.

## Estructura del proyecto
- app.py: servidor HTTP local, interfaz web y validacion/observabilidad (v1.1).
- runner.py: motor determinista de evaluacion (MAX_DEPTH=3).
- criterios.md: criterios y reglas de evaluacion.
- tests/test_n3n.py: suite de 28 pruebas unitarias (unittest).
- DOCUMENTACION_MAESTRA_N3N.md: documentacion general de referencia.

## Pruebas
python -m unittest discover -s tests -v

## Alcance y seguridad
Pensado para uso y pruebas locales (127.0.0.1). Antes de exponerlo en red o produccion, agrega autenticacion, HTTPS, rate limiting y validacion humana previa.

## Autoria y Uso

- Creador: Cristian Felipe Gonzalez Diaz (@Cris-Diaz-EP)
- Perfil profesional: LinkedIn ([TU_URL_DE_LINKEDIN])

Aviso de derechos: Proyecto y metodologia creados por Cristian Felipe Gonzalez Diaz. Publicado con fines de demostracion tecnica y portafolio profesional. Todos los derechos reservados — no constituye software de codigo abierto ni autoriza su redistribucion, modificacion o uso comercial sin permiso expreso del autor.
