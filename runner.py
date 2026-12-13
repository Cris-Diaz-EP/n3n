import argparse
import hashlib
import json
import sys
from pathlib import Path
from types import MappingProxyType
from typing import Any

MAX_DEPTH = 3
MAX_RULES_BYTES = 65536
MAX_RULE_ENTRIES = 128

VALID_TYPES = {"indispensable", "additional", "noise"}
VALID_ROOT_KEYS = {"evidence", "requirements"}
VALID_REQUIREMENT_KEYS = {"type", "requirement", "evidence", "via_translation", "highlight_noise"}

REQUIRED_RULES_ROOT_KEYS = {
    "schema_version",
    "max_depth",
    "weights",
    "thresholds",
    "equivalences",
    "noise_keywords",
}
REQUIRED_WEIGHT_KEYS = {"IND_TRAD"}
REQUIRED_THRESHOLD_KEYS = {"noise_fail_below", "approve_at_or_above"}
REQUIRED_EQUIVALENCE_KEYS = {"valid", "prohibited"}

DEFAULT_RULES_PATH = Path(__file__).resolve().parent / "rules.json"


def _reject_duplicate_keys(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    keys = [key for key, _ in pairs]
    if len(keys) != len(set(keys)):
        raise ValueError("Duplicate keys are not allowed in rules JSON (fail-closed).")
    return dict(pairs)


def normalize(text: str) -> str:
    return " ".join(text.lower().strip().split())


def is_canonical_normalized(text: str) -> bool:
    return isinstance(text, str) and len(text) > 0 and text == normalize(text)


def _is_number(val: Any) -> bool:
    return isinstance(val, (int, float)) and not isinstance(val, bool)


def validate_input(case: Any) -> str | None:
    if not isinstance(case, dict):
        return "Input payload must be a JSON object."

    unknown_root = set(case.keys()) - VALID_ROOT_KEYS
    if unknown_root:
        return f"Fail-closed: unknown root fields: {sorted(unknown_root)}"

    if "evidence" not in case or not isinstance(case["evidence"], list):
        return "Field 'evidence' is required and must be a list."

    if not all(isinstance(item, str) for item in case["evidence"]):
        return "All items in 'evidence' must be strings."

    if "requirements" not in case or not isinstance(case["requirements"], list):
        return "Field 'requirements' is required and must be a list."

    for idx, req in enumerate(case["requirements"]):
        if not isinstance(req, dict):
            return f"Requirement at index {idx} must be an object."

        unknown_req = set(req.keys()) - VALID_REQUIREMENT_KEYS
        if unknown_req:
            return f"Fail-closed: requirement at index {idx} has unknown fields: {sorted(unknown_req)}"

        req_type = req.get("type", "indispensable")
        if not isinstance(req_type, str) or req_type.lower().strip() not in VALID_TYPES:
            return f"Requirement at index {idx} has invalid 'type'."

        if "requirement" not in req or not isinstance(req["requirement"], str) or not req["requirement"].strip():
            return f"Requirement at index {idx} requires a non-empty 'requirement' string."

        if "evidence" in req and req["evidence"] is not None and not isinstance(req["evidence"], str):
            return f"Requirement at index {idx} field 'evidence' must be a string."

        if "via_translation" in req and not isinstance(req["via_translation"], bool):
            return f"Requirement at index {idx} field 'via_translation' must be a boolean."

        if "highlight_noise" in req and not isinstance(req["highlight_noise"], bool):
            return f"Requirement at index {idx} field 'highlight_noise' must be a boolean."

    return None


def load_rules(rules_path: Path = DEFAULT_RULES_PATH) -> tuple[dict[str, Any], str]:
    target = Path(rules_path)
    if not target.exists() or not target.is_file():
        raise FileNotFoundError(f"Rules file not found: {target}")

    raw_bytes = target.read_bytes()
    if len(raw_bytes) > MAX_RULES_BYTES:
        raise ValueError(f"Rules file exceeds maximum size ({MAX_RULES_BYTES} bytes).")
    if raw_bytes.startswith(b"\xef\xbb\xbf"):
        raise ValueError("Rules file must be UTF-8 without BOM (fail-closed).")

    sha256_hex = hashlib.sha256(raw_bytes).hexdigest()

    try:
        payload = json.loads(raw_bytes.decode("utf-8"), object_pairs_hook=_reject_duplicate_keys)
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise ValueError(f"Invalid rules JSON/UTF-8: {exc}") from exc

    if not isinstance(payload, dict):
        raise ValueError("Rules root must be a JSON object.")
    if set(payload.keys()) != REQUIRED_RULES_ROOT_KEYS:
        raise ValueError("Rules root keys mismatch.")

    if type(payload["schema_version"]) is not int or payload["schema_version"] != 1:
        raise ValueError("schema_version must be integer 1.")

    if type(payload["max_depth"]) is not int or payload["max_depth"] != MAX_DEPTH:
        raise ValueError(f"max_depth must equal {MAX_DEPTH}.")

    weights = payload["weights"]
    if not isinstance(weights, dict) or set(weights.keys()) != REQUIRED_WEIGHT_KEYS:
        raise ValueError("weights must contain exact key IND_TRAD.")
    ind_trad = weights["IND_TRAD"]
    if not _is_number(ind_trad) or not (0.0 < float(ind_trad) < 1.0):
        raise ValueError("IND_TRAD weight must be strictly between 0 and 1.")

    thresholds = payload["thresholds"]
    if not isinstance(thresholds, dict) or set(thresholds.keys()) != REQUIRED_THRESHOLD_KEYS:
        raise ValueError("thresholds must contain exact keys noise_fail_below and approve_at_or_above.")
    low_t = thresholds["noise_fail_below"]
    high_t = thresholds["approve_at_or_above"]
    if not _is_number(low_t) or not _is_number(high_t):
        raise ValueError("thresholds values must be numeric.")
    low_f = float(low_t)
    high_f = float(high_t)
    if not (0.0 < low_f < high_f <= 100.0):
        raise ValueError("thresholds must satisfy 0 < noise_fail_below < approve_at_or_above <= 100.")

    equiv = payload["equivalences"]
    if not isinstance(equiv, dict) or set(equiv.keys()) != REQUIRED_EQUIVALENCE_KEYS:
        raise ValueError("equivalences must contain exact keys valid and prohibited.")

    valid_raw = equiv["valid"]
    prohibited_raw = equiv["prohibited"]
    noise_raw = payload["noise_keywords"]

    if not isinstance(valid_raw, dict) or len(valid_raw) > MAX_RULE_ENTRIES:
        raise ValueError("equivalences.valid must be a bounded object.")
    if not isinstance(prohibited_raw, list) or len(prohibited_raw) > MAX_RULE_ENTRIES:
        raise ValueError("equivalences.prohibited must be a bounded list.")
    if not isinstance(noise_raw, list) or len(noise_raw) > MAX_RULE_ENTRIES:
        raise ValueError("noise_keywords must be a bounded list.")

    valid_norm: dict[str, str] = {}
    for k, v in valid_raw.items():
        if not is_canonical_normalized(k) or not isinstance(v, str) or not v.strip():
            raise ValueError("equivalences.valid keys must be normalized non-empty strings and values non-empty strings.")
        valid_norm[k] = normalize(v)

    prohibited_set: set[str] = set()
    for item in prohibited_raw:
        if not is_canonical_normalized(item):
            raise ValueError("equivalences.prohibited entries must be normalized non-empty strings.")
        prohibited_set.add(item)

    if set(valid_norm.keys()) & prohibited_set:
        raise ValueError("equivalences.valid and equivalences.prohibited must not overlap.")

    noise_set: set[str] = set()
    for kw in noise_raw:
        if not is_canonical_normalized(kw):
            raise ValueError("noise_keywords entries must be normalized non-empty strings.")
        noise_set.add(kw)

    frozen_rules = {
        "schema_version": 1,
        "max_depth": MAX_DEPTH,
        "weights": MappingProxyType({"IND_TRAD": float(ind_trad)}),
        "thresholds": MappingProxyType({"noise_fail_below": low_f, "approve_at_or_above": high_f}),
        "valid_equivalences": MappingProxyType(valid_norm),
        "prohibited_equivalences": frozenset(prohibited_set),
        "noise_keywords": frozenset(noise_set),
    }
    return frozen_rules, sha256_hex


def get_rules_sha256(rules_path: Path = DEFAULT_RULES_PATH) -> str:
    _, sha256_hex = load_rules(rules_path)
    return sha256_hex


def validate_criteria(criteria_path: Path) -> str:
    if not criteria_path.exists():
        raise FileNotFoundError(f"Criteria file not found: {criteria_path}")
    content = criteria_path.read_text(encoding="utf-8")
    if "MAX_DEPTH = 3" not in content:
        raise ValueError("Criteria file does not declare MAX_DEPTH = 3")
    return content


def classify_requirement(
    item: dict[str, Any],
    evidence_set: set[str],
    rules: dict[str, Any] | None = None,
) -> tuple[str, str]:
    # Matching is deterministic and by whole normalized phrase: `noise_keywords`,
    # `prohibited` and `valid` entries match only when the requirement text equals
    # the entry (case/space-insensitive), not when it merely contains it.
    active_rules = rules if rules is not None else load_rules()[0]
    req_type = item.get("type", "indispensable").lower().strip()
    requirement = item.get("requirement", "").strip()
    req_norm = normalize(requirement)
    raw_ev = item.get("evidence", "")
    evidence = normalize(raw_ev if isinstance(raw_ev, str) else "")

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


def run_audit(
    case: dict[str, Any],
    criteria_path: Path,
    rules: dict[str, Any] | None = None,
) -> dict[str, Any]:
    input_error = validate_input(case)
    if input_error:
        raise ValueError(input_error)
    validate_criteria(criteria_path)

    active_rules = rules if rules is not None else load_rules()[0]
    ind_trad_weight = float(active_rules["weights"]["IND_TRAD"])
    low_threshold = float(active_rules["thresholds"]["noise_fail_below"])
    high_threshold = float(active_rules["thresholds"]["approve_at_or_above"])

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
        code, message = classify_requirement(item, declared_evidence, rules=active_rules)
        if code in {"IND_OK", "IND_TRAD", "IND_GAP"}:
            total_indispensable += 1
            if code == "IND_OK":
                indispensable_score += 1.0
            elif code == "IND_TRAD":
                indispensable_score += ind_trad_weight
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
    elif percentage < low_threshold:
        status = "NOISE_FAIL"
        action = f"Discard or revise the case because verified indispensable evidence is below the {low_threshold:g}% threshold."
    elif percentage >= high_threshold and not has_critical_gap and not has_translation:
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
    parser.add_argument("--rules", type=Path, default=DEFAULT_RULES_PATH, help="Path to rules.json")
    parser.add_argument("--output", type=Path, default=None, help="Optional path to save report.json")
    args = parser.parse_args()

    try:
        loaded_rules, _ = load_rules(args.rules)
        case_data = json.loads(args.case.read_text(encoding="utf-8"))
        report = run_audit(case_data, args.criteria, rules=loaded_rules)
    except (OSError, UnicodeDecodeError, json.JSONDecodeError, ValueError) as exc:
        print(f"n3n error: {type(exc).__name__}: {exc}", file=sys.stderr)
        sys.exit(2)
    output_json = json.dumps(report, indent=2, ensure_ascii=False)

    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(output_json + chr(10), encoding="utf-8")

    print(output_json)


if __name__ == "__main__":
    main()
