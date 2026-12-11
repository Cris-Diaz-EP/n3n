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

TIPOS_VALIDOS = {"indispensable", "adicional", "ruido"}

EQUIVALENCIAS_VALIDAS = {
    "diseno de sistemas agenticos": "orquestacion modular de skills / flujos con validacion",
    "workflow orchestration": "orquestacion modular de skills / flujos con validacion",
    "agentic systems design": "modular skill / workflow orchestration with validation",
    "seguridad y proteccion de datos en ia": "enmascaramiento local de datos + reglas de bloqueo",
    "ai data security and protection": "local data masking + blocking rules",
    "evaluacion y depuracion de llms (evals)": "pruebas de estres, control de fallos y bitacoras de salida",
    "llm evaluation and debugging (evals)": "stress testing, failure controls, and output logs",
}

EQUIVALENCIAS_PROHIBIDAS = {
    "implementacion de servidor mcp",
    "mcp server implementation",
    "bases de datos vectoriales / rag",
    "vector databases / rag",
    "rag",
    "mcp",
}

NOISE_KEYWORDS = {
    "proactive",
    "passion",
    "dynamic environment",
    "proactivo",
    "pasion",
    "entorno dinamico",
}


def normalizar(texto: str) -> str:
    return " ".join(texto.lower().strip().split())


def validar_criterios(ruta_criterios: Path) -> str:
    if not ruta_criterios.exists():
        raise FileNotFoundError(f"Criteria file not found: {ruta_criterios}")
    contenido = ruta_criterios.read_text(encoding="utf-8")
    if "MAX_DEPTH = 3" not in contenido:
        raise ValueError("Criteria file does not declare MAX_DEPTH = 3")
    return contenido


def clasificar_requisito(item: dict[str, Any], evidencia_set: set[str]) -> tuple[str, str]:
    tipo = item.get("tipo", "indispensable").lower().strip()
    requisito = item.get("requisito", "").strip()
    req_norm = normalizar(requisito)
    evidencia = normalizar(item.get("evidencia", ""))

    if tipo == "ruido" or req_norm in NOISE_KEYWORDS:
        return "NOISE", f"Noise or non-technical item discarded: {requisito}"

    if req_norm in EQUIVALENCIAS_PROHIBIDAS:
        return "IND_GAP", f"Real gap in {requisito} (prohibited equivalence without direct verification)"

    if evidencia and evidencia in evidencia_set:
        if tipo == "adicional":
            return "ADD_OK", f"Optional requirement verified: {requisito}"
        if item.get("via_traduccion", False) or req_norm in EQUIVALENCIAS_VALIDAS:
            return "IND_TRAD", f"Pending or partial translation in {requisito}"
        return "IND_OK", f"Indispensable requirement verified: {requisito}"

    if tipo == "adicional":
        return "ADD_GAP", f"Optional requirement without evidence: {requisito}"

    return "IND_GAP", f"Real gap in {requisito} (no declared evidence)"


def ejecutar_auditoria(caso: dict[str, Any], ruta_criterios: Path) -> dict[str, Any]:
    validar_criterios(ruta_criterios)

    pasos = 1  # Level 1: load and validate criteria standard
    evidencia_declarada = {normalizar(e) for e in caso.get("evidencias", [])}
    requisitos = caso.get("requisitos", [])

    pasos += 1  # Level 2: classify requirements and compute cutoff metrics
    puntaje_ind = 0.0
    total_ind = 0
    tiene_trad = False
    tiene_gap_critico = False
    hallazgos: list[str] = []

    # MAX_DEPTH bounds evaluation stage depth and reported costo_pasos (levels 1..3),
    # while hallazgos_acotados bounds reported critical findings without inactive loop breaks.
    for item in requisitos:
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

    pasos = min(pasos + 1, MAX_DEPTH)  # Level 3: synthesis and final verdict (strict cutoff)

    porcentaje = (puntaje_ind / total_ind * 100.0) if total_ind > 0 else 0.0
    hallazgos_acotados = hallazgos[:3]

    if porcentaje < 50.0:
        estado = "FALLO_RUIDO"
        accion = "Discard or revise the case because verified indispensable evidence is below the 50% threshold."
    elif porcentaje >= 75.0 and not tiene_gap_critico and not tiene_trad:
        estado = "APROBADO"
        accion = "Proceed with verified evidence without additional adjustments."
    else:
        estado = "REQUIERE_HITL"
        accion = "Refine verifiable keywords or validate gaps with human review before proceeding."

    puntaje_str = f"{puntaje_ind:g}/{total_ind}"

    return {
        "estado": estado,
        "puntaje_indispensables": puntaje_str,
        "hallazgos_criticos": hallazgos_acotados,
        "costo_pasos": pasos,
        "accion_sugerida": accion,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="Minimal deterministic evaluator n3n (MAX_DEPTH = 3)")
    parser.add_argument("--caso", type=Path, required=True, help="Path to input JSON")
    parser.add_argument("--criterios", type=Path, default=Path("criterios.md"))
    parser.add_argument("--salida", type=Path, default=None, help="Optional path to save report.json")
    args = parser.parse_args()

    caso_data = json.loads(args.caso.read_text(encoding="utf-8"))
    reporte = ejecutar_auditoria(caso_data, args.criterios)
    salida_json = json.dumps(reporte, indent=2, ensure_ascii=False)

    if args.salida:
        args.salida.parent.mkdir(parents=True, exist_ok=True)
        args.salida.write_text(salida_json + "\\n", encoding="utf-8")

    print(salida_json)


if __name__ == "__main__":
    main()
