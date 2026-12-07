import argparse
import json
from pathlib import Path
from typing import Any

MAX_DEPTH = 3

PESOS = {
    "IND_OK": 1.0,
    "IND_TRAD": 0.8,
    "IND_GAP": 0.0,
    "ADD_OK": 0.2,
    "ADD_GAP": 0.0,
    "NOISE": 0.0,
}

EQUIVALENCIAS_VALIDAS = {
    "diseno de sistemas agenticos": "orquestacion modular de skills / flujos con validacion",
    "workflow orchestration": "orquestacion modular de skills / flujos con validacion",
    "seguridad y proteccion de datos en ia": "enmascaramiento local de datos + reglas de bloqueo",
    "evaluacion y depuracion de llms (evals)": "pruebas de estres, control de fallos y bitacoras de salida",
}

EQUIVALENCIAS_PROHIBIDAS = {
    "implementacion de servidor mcp",
    "bases de datos vectoriales / rag",
    "rag",
    "mcp",
}


def normalizar(texto: str) -> str:
    return " ".join(texto.lower().strip().split())


def validar_criterios(ruta_criterios: Path) -> str:
    if not ruta_criterios.exists():
        raise FileNotFoundError(f"No se encuentra {ruta_criterios}")
    contenido = ruta_criterios.read_text(encoding="utf-8")
    if "MAX_DEPTH = 3" not in contenido:
        raise ValueError("criterios.md no declara MAX_DEPTH = 3")
    return contenido


def clasificar_requisito(item: dict[str, Any], evidencia_set: set[str]) -> tuple[str, str]:
    tipo = item.get("tipo", "indispensable").lower().strip()
    requisito = item.get("requisito", "").strip()
    req_norm = normalizar(requisito)
    evidencia = normalizar(item.get("evidencia", ""))

    if tipo == "ruido" or req_norm in {"proactivo", "pasion", "entorno dinamico"}:
        return "NOISE", f"Ruido o requisito no tecnico descartado: {requisito}"

    if req_norm in EQUIVALENCIAS_PROHIBIDAS and evidencia not in evidencia_set:
        return "IND_GAP", f"Brecha real en {requisito} (sin evidencia verificable)"

    if evidencia and evidencia in evidencia_set:
        if tipo == "adicional":
            return "ADD_OK", f"Adicional verificado: {requisito}"
        if item.get("via_traduccion", False) or req_norm in EQUIVALENCIAS_VALIDAS:
            return "IND_TRAD", f"Traduccion pendiente/parcial en {requisito}"
        return "IND_OK", f"Indispensable verificado: {requisito}"

    if tipo == "adicional":
        return "ADD_GAP", f"Adicional sin evidencia: {requisito}"

    return "IND_GAP", f"Brecha real en {requisito} (sin evidencia declarada)"


def ejecutar_auditoria(caso: dict[str, Any], ruta_criterios: Path) -> dict[str, Any]:
    validar_criterios(ruta_criterios)

    pasos = 1  # Nivel 1: carga y validacion de estandar
    evidencia_declarada = {normalizar(e) for e in caso.get("evidencias", [])}
    requisitos = caso.get("requisitos", [])

    pasos += 1  # Nivel 2: clasificacion y calculo de corte
    puntaje_ind = 0.0
    total_ind = 0
    tiene_trad = False
    tiene_gap_critico = False
    hallazgos: list[str] = []

    for item in requisitos:
        if pasos > MAX_DEPTH:
            break
        codigo, mensaje = clasificar_requisito(item, evidencia_declarada)
        if codigo in {"IND_OK", "IND_TRAD", "IND_GAP"}:
            total_ind += 1
            puntaje_ind += PESOS[codigo]
            if codigo == "IND_TRAD":
                tiene_trad = True
                hallazgos.append(mensaje)
            elif codigo == "IND_GAP":
                tiene_gap_critico = True
                hallazgos.append(mensaje)
        elif codigo == "NOISE" and item.get("resaltar_ruido", False):
            hallazgos.append(mensaje)

    pasos = min(pasos + 1, MAX_DEPTH)  # Nivel 3: sintesis y veredicto final (corte estricto)

    porcentaje = (puntaje_ind / total_ind * 100.0) if total_ind > 0 else 0.0
    hallazgos_acotados = hallazgos[:3]

    if porcentaje < 50.0:
        estado = "FALLO_RUIDO"
        accion = "Descartar o replantear el caso por debajo del umbral minimo de evidencia."
    elif porcentaje >= 75.0 and not tiene_gap_critico and not tiene_trad:
        estado = "APROBADO"
        accion = "Avanzar con la evidencia verificada sin ajustes adicionales."
    else:
        estado = "REQUIERE_HITL"
        accion = "Ajustar palabras clave verificables o validar brechas antes de avanzar."

    puntaje_str = f"{puntaje_ind:g}/{total_ind}"

    return {
        "estado": estado,
        "puntaje_indispensables": puntaje_str,
        "hallazgos_criticos": hallazgos_acotados,
        "costo_pasos": pasos,
        "accion_sugerida": accion,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="Motor minimalista n3n (MAX_DEPTH = 3)")
    parser.add_argument("--caso", type=Path, required=True, help="Ruta a JSON de entrada")
    parser.add_argument("--criterios", type=Path, default=Path("criterios.md"))
    parser.add_argument("--salida", type=Path, default=None, help="Ruta opcional para guardar reporte.json")
    args = parser.parse_args()

    caso_data = json.loads(args.caso.read_text(encoding="utf-8"))
    reporte = ejecutar_auditoria(caso_data, args.criterios)
    salida_json = json.dumps(reporte, indent=2, ensure_ascii=False)

    if args.salida:
        args.salida.parent.mkdir(parents=True, exist_ok=True)
        args.salida.write_text(salida_json + "\n", encoding="utf-8")

    print(salida_json)


if __name__ == "__main__":
    main()
