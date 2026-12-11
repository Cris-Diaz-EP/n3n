# n3n

Motor de evaluacion determinista con interfaz web local y API HTTP ligera, con validacion fail-closed, trazabilidad segura y supervision humana (Human-in-the-Loop / HITL) en casos ambiguos.

> **Documentacion del repositorio (en orden):**
> 1. [Guia explicativa](./docs/GUIA_EXPLICATIVA.md)
> 2. [Errores y mejoras](./docs/ERRORES_Y_MEJORAS.md)
> 3. [Pruebas y mediciones](./docs/PRUEBAS_Y_MEDICIONES.md)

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

## Supervision humana (HITL)

El sistema n3n integra revision humana como parte de su analisis:

1. **Validacion fail-closed:** ante JSON invalido, contenido excesivo, estructura incorrecta o tipos no admitidos, la solicitud se rechaza sin invocar el motor.
2. **Compuerta HITL:** si el motor identifica traducciones parciales, brechas verificables o cumplimiento insuficiente, puede devolver `REQUIERE_HITL` en lugar de presentar el caso como aprobado automaticamente.
3. **Decision responsable:** el motor produce un veredicto determinista y recomienda una accion, pero la aprobacion, validacion documental y decision operativa corresponden a la persona responsable que revise el caso.

## Estructura del proyecto
- README.md: portada ejecutiva y enlace ordenado a la documentacion en `docs/`.
- docs/GUIA_EXPLICATIVA.md: guia explicativa de uso, arquitectura y compuerta HITL.
- docs/ERRORES_Y_MEJORAS.md: registro de incidencias, diagnostico y mejoras aplicadas.
- docs/PRUEBAS_Y_MEDICIONES.md: ejecucion de pruebas unitarias y mediciones.
- app.py: servidor HTTP local, interfaz web y validacion/observabilidad (v1.1).
- runner.py: motor determinista de evaluacion (MAX_DEPTH=3).
- criterios.md: criterios y reglas de evaluacion.
- tests/test_n3n.py: suite de 28 pruebas unitarias (unittest).

## Pruebas
python -m unittest discover -s tests -v

## Alcance y seguridad
Pensado para uso y pruebas locales (127.0.0.1). Antes de exponerlo en red o produccion, agrega autenticacion, HTTPS, rate limiting y validacion humana previa.

## Autoria y contacto

n3n es una obra original creada y desarrollada por:

**Cristian Felipe Gonzalez Diaz**
*(Identificado como **Cris-Diaz-EP** en entornos tecnicos y de desarrollo)*

- **GitHub:** [@Cris-Diaz-EP](https://github.com/Cris-Diaz-EP)
- **LinkedIn:** [Cristian Felipe Gonzalez Diaz](https://www.linkedin.com/in/cristian-gonzalez-diaz-azimut/)
- **Contacto directo:** [azimut.protocol@proton.me](mailto:azimut.protocol@proton.me)

### Derechos de autor y propiedad intelectual

Copyright (c) 2026 Cristian Felipe Gonzalez Diaz. **Todos los derechos reservados.**

La autoria intelectual, el diseno y los textos de este repositorio pertenecen exclusivamente a Cristian Felipe Gonzalez Diaz. Este repositorio se publica unicamente con fines de demostracion tecnica, evaluacion y portafolio profesional.

**Se permite** su lectura, descarga (clonacion) y uso personal o de evaluacion interna sin fines de lucro, siempre que se conserve intacta la atribucion de autoria original y la integridad de sus reglas.

**Queda prohibido** corromper o alterar su contenido para presentarlo como obra propia, el plagio, la atribucion de autoria ajena, su redistribucion publica o su uso comercial sin autorizacion expresa y por escrito del autor. Consulta el archivo [`LICENSE`](LICENSE).
