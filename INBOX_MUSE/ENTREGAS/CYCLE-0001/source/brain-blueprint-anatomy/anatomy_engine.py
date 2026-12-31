"""Blueprint Anatomy Engine v1: planejamento e ajuste numérico, sem modificar modelos.

Dependência de execução: biblioteca padrão Python. O MB-Lab é acessado
separadamente pelo mblab_adapter.py. Nenhuma função autoriza exportação.
"""
from __future__ import annotations
import hashlib
import json
import math
import re

SCHEMA = "mwbs.anatomy.v1"
MEASUREMENT_UNIT = "m"
PROJECT_ID = re.compile(r"^[a-zA-Z0-9][a-zA-Z0-9_-]{0,63}$")


class AnatomyError(ValueError):
    """Entrada anatômica inválida ou não verificável."""


def number(value, label, *, minimum=None, maximum=None):
    if isinstance(value, bool) or not isinstance(value, (float, int)):
        raise AnatomyError(label + ": número real obrigatório")
    value = float(value)
    if not math.isfinite(value):
        raise AnatomyError(label + ": NaN/infinito proibido")
    if minimum is not None and value < minimum:
        raise AnatomyError(label + ": abaixo do mínimo")
    if maximum is not None and value > maximum:
        raise AnatomyError(label + ": acima do máximo")
    return value


def _metrics(targets):
    if not isinstance(targets, dict) or not targets:
        raise AnatomyError("target_measurements_m: dicionário obrigatório")
    output = {}
    for name, entry in targets.items():
        if not isinstance(name, str) or not re.fullmatch(r"[a-z][a-z0-9_]{1,63}", name):
            raise AnatomyError("identificador de medida inválido")
        if not isinstance(entry, dict):
            raise AnatomyError(name + ": estrutura de medida inválida")
        output[name] = {
            "target_m": number(entry.get("target_m"), name + ".target_m", minimum=0.00001),
            "tolerance_m": number(entry.get("tolerance_m"), name + ".tolerance_m", minimum=0.000001),
            "weight": number(entry.get("weight", 1.0), name + ".weight", minimum=0.000001)
        }
    return output


def evaluate_measurements(targets, observed):
    """QA numérico: tolerâncias em metros, sem alegar aprovação visual/anatômica."""
    expected = _metrics(targets)
    if not isinstance(observed, dict):
        raise AnatomyError("observed: dicionário obrigatório")
    deviations = {}
    weighted_square = 0.0
    weight_sum = 0.0
    for name, target in expected.items():
        if name not in observed:
            raise AnatomyError("medida observada ausente: " + name)
        value = number(observed[name], "observed." + name, minimum=0.0)
        delta = value - target["target_m"]
        tolerance = target["tolerance_m"]
        deviations[name] = {
            "observed_m": value,
            "target_m": target["target_m"],
            "error_m": delta,
            "within_tolerance": abs(delta) <= tolerance,
            "normalized_error": delta / tolerance
        }
        weighted_square += target["weight"] * (delta / tolerance) ** 2
        weight_sum += target["weight"]
    return {
        "metric_score": math.sqrt(weighted_square / weight_sum),
        "metrics_within_tolerance": all(v["within_tolerance"] for v in deviations.values()),
        "deviations": deviations,
        "visual_qa": "NOT_TESTED",
        "production_gate": "HOLD"
    }


def _bounds(bounds):
    if not isinstance(bounds, dict) or not bounds:
        raise AnatomyError("ranges: necessário ao menos um parâmetro")
    if len(bounds) > 32:
        raise AnatomyError("ranges: limite de 32 parâmetros")
    checked = {}
    for name, pair in bounds.items():
        if not isinstance(name, str) or not re.fullmatch(r"[a-z][a-z0-9_]{1,63}", name):
            raise AnatomyError("nome de parâmetro inválido")
        if not isinstance(pair, (list, tuple)) or len(pair) != 2:
            raise AnatomyError(name + ": limite [min,max] obrigatório")
        low = number(pair[0], name + ".min")
        high = number(pair[1], name + ".max")
        if high <= low:
            raise AnatomyError(name + ": limite superior deve exceder inferior")
        checked[name] = (low, high)
    return checked


def fit_morph_parameters(targets, ranges, evaluator, *, initial=None, rounds=8):
    """Busca determinística limitada; retorna RECOMENDAÇÕES, nunca aplica morphs.

    evaluator(params)->dict de medidas em metros. O chamador deve executar
    a avaliação SOMENTE numa cópia staging e restaurar qualquer estado mutado.
    """
    validated = _metrics(targets)
    bounds = _bounds(ranges)
    if not callable(evaluator):
        raise AnatomyError("evaluator deve ser uma função")
    if isinstance(rounds, bool) or not isinstance(rounds, int) or not 1 <= rounds <= 20:
        raise AnatomyError("rounds inválido")
    if initial is not None and (not isinstance(initial, dict) or set(initial) != set(bounds)):
        raise AnatomyError("initial deve conter exatamente os parâmetros")
    current = {}
    for name, (low, high) in bounds.items():
        current[name] = number(initial[name], name, minimum=low, maximum=high) if initial is not None else (low + high) / 2
    best_report = evaluate_measurements(validated, evaluator(dict(current)))
    best = best_report["metric_score"]
    evaluations = 1
    for iteration in range(rounds):
        changed = False
        for name, (low, high) in bounds.items():
            step = (high - low) / (2 ** (iteration + 2))
            for direction in (-1, 1):
                candidate = dict(current)
                candidate[name] = min(high, max(low, current[name] + direction * step))
                if candidate[name] == current[name]:
                    continue
                report = evaluate_measurements(validated, evaluator(candidate))
                evaluations += 1
                if report["metric_score"] + 1e-12 < best:
                    best = report["metric_score"]
                    best_report = report
                    current = candidate
                    changed = True
        if best_report["metrics_within_tolerance"]:
            break
        if not changed and iteration == rounds - 1:
            break
    return {
        "schema": SCHEMA,
        "decision": "SUGGESTION_ONLY",
        "suggested_parameters": current,
        "measurements_qa": best_report,
        "evaluations": evaluations,
        "apply_to_original": False,
        "production_gate": "HOLD"
    }


def create_plan(project_id, *, template, target_measurements_m, references,
                source_addon="MBLab", anatomy_object=None):
    """Plano anatômico versionado; a fonte de escala/referências fica explícita."""
    if not isinstance(project_id, str) or not PROJECT_ID.fullmatch(project_id):
        raise AnatomyError("project_id inválido")
    targets = _metrics(target_measurements_m)
    if not isinstance(template, str) or not template.strip():
        raise AnatomyError("template MB-Lab obrigatório")
    if not isinstance(references, list):
        raise AnatomyError("references precisa ser lista de fontes verificáveis")
    verified_views = set()
    scale_ok = False
    verified = []
    for ref in references:
        if not isinstance(ref, dict):
            raise AnatomyError("referência inválida")
        if ref.get("verified") is not True:
            continue
        view = ref.get("view")
        digest = ref.get("sha256")
        if not isinstance(view, str) or not isinstance(digest, str) or not re.fullmatch(r"[a-fA-F0-9]{64}", digest):
            raise AnatomyError("referência verificada exige view e sha256")
        verified_views.add(view)
        scale_ok = scale_ok or ref.get("scale_calibrated") is True
        verified.append({"view": view, "sha256": digest.lower(), "scale_calibrated": ref.get("scale_calibrated") is True})
    holds = []
    if not {"front", "side", "back"}.issubset(verified_views):
        holds.append("verified_multiview_references_missing")
    if not scale_ok:
        holds.append("physical_scale_evidence_missing")
    holds += ["human_anatomy_review_missing", "independent_multiview_qa_missing", "rig_deformation_qa_missing"]
    result = {
        "schema": SCHEMA,
        "project_id": project_id,
        "source_addon": source_addon,
        "template": template,
        "anatomy_object": anatomy_object,
        "units": MEASUREMENT_UNIT,
        "target_measurements_m": targets,
        "reference_evidence": verified,
        "steps": [
            "Conferir referências originais multivista e escala física em metros",
            "Escolher modelo-base MB-Lab compatível e preservar malha/rig/UV",
            "Medir pontos anatômicos e registrar índices estáveis dos vértices",
            "Comparar medidas e otimizar parâmetros em staging reversível",
            "Revisar silhueta, articulações e continuidade de superfície em oito vistas",
            "Verificar deformação do rig, colisões e encaixe futuro de roupa/cabelo",
            "Solicitar revisão humana e QA independente antes de produção"
        ],
        "holds": holds,
        "fit_status": "NOT_EVALUATED",
        "geometry_status": "NOT_EVALUATED",
        "production_gate": "HOLD",
        "export_gate": "HOLD",
        "approval": False
    }
    result["plan_sha256"] = hashlib.sha256(json.dumps(result, sort_keys=True, ensure_ascii=False, separators=(",", ":")).encode("utf8")).hexdigest()
    return result
