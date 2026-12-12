import argparse
import hashlib
import json
import sys
from pathlib import Path
from typing import Any

MAX_DEPTH = 3

WEIGHTS = {
    "IND_OK": 1.0,
    "IND_TRAD": 0.8,
    "IND_GAP": 0.0,
    "ADD_OK": 0.2,
    "ADD_GAP": 0.0,
    "NOISE": 0.0,
}

VALID_TYPES = {"indispensable", "additional", "noise"}

VALID_EQUIVALENCES = {
    "agentic systems design": "modular skill / workflow orchestration with validation",
    "workflow orchestration": "modular skill / workflow orchestration with validation",
    "ai data security and protection": "local data masking + blocking rules",
    "llm evaluation and debugging (evals)": "stress testing, failure controls, and output logs",
}

PROHIBITED_EQUIVALENCES = {
    "mcp server implementation",
    "vector databases / rag",
    "rag",
    "mcp",
}

NOISE_KEYWORDS = {
    "proactive",
    "passion",
    "dynamic environment",
}


def normalize(text: str) -> str:
    return " ".join(text.lower().strip().split())


VALID_ROOT_KEYS = {"evidence", "requirements"}
VALID_REQUIREMENT_KEYS = {"type", "requirement", "evidence", "via_translation", "highlight_noise"}


def validate_input(case: object) -> str | None:
    """Fail-closed structural validation. Returns an error message or None if valid."""
    if not isinstance(case, dict):
        return "JSON root must be an object."

    if "evidence" not in case or "requirements" not in case:
        return 'JSON must include "evidence" and "requirements" keys.'

    unknown_keys = set(case.keys()) - VALID_ROOT_KEYS
    if unknown_keys:
        return "Unrecognized keys in JSON root (rejected by fail-closed policy)."

    evidence_list = case.get("evidence")
    requirements = case.get("requirements")

    if not isinstance(evidence_list, list) or not all(
        isinstance(item, str) for item in evidence_list
    ):
        return '"evidence" must be a list of strings.'

    if not isinstance(requirements, list):
        return '"requirements" must be a list.'

    for index, item in enumerate(requirements):
        if not isinstance(item, dict):
            return f"Requirement {index + 1} must be an object."

        unknown_req_keys = set(item.keys()) - VALID_REQUIREMENT_KEYS
        if unknown_req_keys:
            return f"Requirement {index + 1} contains unrecognized keys (rejected by fail-closed policy)."

        for field in ("type", "requirement", "evidence"):
            if field in item and not isinstance(item[field], str):
                return f'Field "{field}" in requirement {index + 1} must be a string.'

        if "type" in item and item["type"].lower().strip() not in VALID_TYPES:
            return f'Field "type" in requirement {index + 1} must be one of: indispensable, additional, noise.'

        for field in ("via_translation", "highlight_noise"):
            if field in item and not isinstance(item[field], bool):
                return f'Field "{field}" in requirement {index + 1} must be a boolean.'

    return None


def validate_criteria(criteria_path: Path) -> str:
    if not criteria_path.exists():
        raise FileNotFoundError(f"Criteria file not found: {criteria_path}")
    content = criteria_path.read_text(encoding="utf-8")
    if "MAX_DEPTH = 3" not in content:
        raise ValueError("Criteria file does not declare MAX_DEPTH = 3")
    return content


DEFAULT_RULES_PATH = Path(__file__).resolve().parent / "rules.json"
REQUIRED_RULE_KEYS = {"valid_equivalences", "prohibited_equivalences", "noise_keywords"}


def load_rules(rules_path: Path = DEFAULT_RULES_PATH) -> tuple[dict[str, object], str]:
    if not rules_path.exists():
        raise FileNotFoundError(f"Rules file not found: {rules_path}")
    raw_bytes = rules_path.read_bytes()
    if raw_bytes.startswith(b"\xef\xbb\xbf"):
        raise ValueError("Rules file must be UTF-8 without BOM (rejected by fail-closed policy).")
    sha256_hex = hashlib.sha256(raw_bytes).hexdigest()
    payload = json.loads(raw_bytes.decode("utf-8"))
    if not isinstance(payload, dict):
        raise ValueError("Rules JSON root must be an object.")
    if set(payload.keys()) != REQUIRED_RULE_KEYS:
        raise ValueError("Rules JSON must contain exact keys: valid_equivalences, prohibited_equivalences, noise_keywords.")
    ve = payload["valid_equivalences"]
    pe = payload["prohibited_equivalences"]
    nk = payload["noise_keywords"]
    if not isinstance(ve, dict) or not all(isinstance(k, str) and isinstance(v, str) and k.strip() and v.strip() for k, v in ve.items()):
        raise ValueError("valid_equivalences must map non-empty strings to non-empty strings.")
    if not isinstance(pe, list) or not all(isinstance(x, str) and x.strip() for x in pe):
        raise ValueError("prohibited_equivalences must be a list of non-empty strings.")
    if not isinstance(nk, list) or not all(isinstance(x, str) and x.strip() for x in nk):
        raise ValueError("noise_keywords must be a list of non-empty strings.")
    normalized_rules = {
        "valid_equivalences": {normalize(k): normalize(v) for k, v in ve.items()},
        "prohibited_equivalences": {normalize(x) for x in pe},
        "noise_keywords": {normalize(x) for x in nk},
    }
    return normalized_rules, sha256_hex


def get_rules_sha256(rules_path: Path = DEFAULT_RULES_PATH) -> str:
    _, sha256_hex = load_rules(rules_path)
    return sha256_hex


def classify_requirement(item: dict[str, Any], evidence_set: set[str], rules: dict[str, Any] | None = None) -> tuple[str, str]:
    active_rules = rules if rules is not None else load_rules()[0]
    req_type = item.get("type", "indispensable").lower().strip()
    requirement = item.get("requirement", "").strip()
    req_norm = normalize(requirement)
    evidence = normalize(item.get("evidence", ""))

    if req_type == "noise" or req_norm in active_rules["noise_keywords"]:
        return "NOISE", f"Noise or non-technical item discarded: {requirement}"

    if req_norm in active_rules["prohibited_equivalences"]:
        return "IND_GAP", f"Real gap in {requirement} (prohibited equivalence without direct verification)"

    if evidence and evidence in evidence_set:
        if req_type == "additional":
            return "ADD_OK", f"Optional requirement verified: {requirement}"
        if item.get("via_translation", False) or req_norm in active_rules["valid_equivalences"]:
            return "IND_TRAD", f"Pending or partial translation in {requirement}"
        return "IND_OK", f"Indispensable requirement verified: {requirement}"

    if req_type == "additional":
        return "ADD_GAP", f"Optional requirement without evidence: {requirement}"

    return "IND_GAP", f"Real gap in {requirement} (no declared evidence)"


def run_audit(case: dict[str, Any], criteria_path: Path) -> dict[str, Any]:
    input_error = validate_input(case)
    if input_error:
        raise ValueError(input_error)
    validate_criteria(criteria_path)

    steps = 1
    declared_evidence = {normalize(e) for e in case.get("evidence", [])}
    requirements = case.get("requirements", [])

    steps += 1
    indispensable_score = 0.0
    total_indispensable = 0
    has_translation = False
    has_critical_gap = False
    findings: list[str] = []

    for item in requirements:
        code, message = classify_requirement(item, declared_evidence)
        if code in {"IND_OK", "IND_TRAD", "IND_GAP"}:
            total_indispensable += 1
            indispensable_score += WEIGHTS[code]
            if code == "IND_TRAD":
                has_translation = True
                findings.append(message)
            elif code == "IND_GAP":
                has_critical_gap = True
                findings.append(message)
        elif code == "NOISE" and item.get("highlight_noise", False):
            findings.append(message)

    steps = min(steps + 1, MAX_DEPTH)

    percentage = (indispensable_score / total_indispensable * 100.0) if total_indispensable > 0 else 0.0
    bounded_findings = findings[:3]

    if total_indispensable == 0:
        status = "REQUIRES_HITL"
        action = "No indispensable requirements to score; a human must review the case before proceeding."
    elif percentage < 50.0:
        status = "NOISE_FAIL"
        action = "Discard or revise the case because verified indispensable evidence is below the 50% threshold."
    elif percentage >= 75.0 and not has_critical_gap and not has_translation:
        status = "APPROVED"
        action = "Proceed with verified evidence without additional adjustments."
    else:
        status = "REQUIRES_HITL"
        action = "Refine verifiable keywords or validate gaps with human review before proceeding."

    score_str = f"{indispensable_score:g}/{total_indispensable}"

    return {
        "status": status,
        "indispensable_score": score_str,
        "critical_findings": bounded_findings,
        "step_cost": steps,
        "suggested_action": action,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="Minimal deterministic evaluator n3n (MAX_DEPTH = 3)")
    parser.add_argument("--case", type=Path, required=True, help="Path to input JSON")
    parser.add_argument("--criteria", type=Path, default=Path("criteria.md"))
    parser.add_argument("--output", type=Path, default=None, help="Optional path to save report.json")
    args = parser.parse_args()

    try:
        case_data = json.loads(args.case.read_text(encoding="utf-8"))
        report = run_audit(case_data, args.criteria)
    except (OSError, UnicodeDecodeError, json.JSONDecodeError, ValueError) as exc:
        print(f"n3n error: {type(exc).__name__}: {exc}", file=sys.stderr)
        sys.exit(2)
    output_json = json.dumps(report, indent=2, ensure_ascii=False)

    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(output_json + "\n", encoding="utf-8")

    print(output_json)


if __name__ == "__main__":
    main()
