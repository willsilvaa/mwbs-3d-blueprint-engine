"""MWBS anatomical proximity scanner (CYCLE-0003, metric definitions v2).

Separate, non-destructive measurement module. Complements MixarVarredura;
never moves/deletes/rebuilds geometry, never corrects automatically.

CYCLE-0003 corrections (ChatGPT audit of CYCLE-0002, items 3-8):
- Thickness AND offset are read directly from the evaluated object's
  Solidify modifier in the same file/copy being measured. Inner/outer
  surface displacement uses the real offset (empirically verified in
  Mixar: offset -1 => shell fully inward, 0 => centred, +1 => outward):
    inner_disp = thickness * (offset - 1) / 2
    outer_disp = thickness * (offset + 1) / 2
    inner_clearance = signed_base + inner_disp
  assert_modifier_matches_json() FAILS if a JSON report diverges from the
  modifier values (thickness or offset) beyond 1e-4 mm / 1e-6.
- Signed distance robustness: unsigned distance is reported separately
  from the sign. Sign is UNKNOWN (never forced) when the sample is near a
  body boundary edge, when the direction to the nearest point is nearly
  tangent to the body face, or when ray-parity inside/outside disagrees
  with the face-normal sign. Body normal sanity is reported separately.
- Boundary-loop classification uses bbox/height-normalized coordinates
  and anatomical rig landmarks, one-to-one matching by position,
  orientation, dimension and landmark distance. Ambiguous or unmatched
  loops are UNKNOWN / REVIEW_REQUIRED, never intentional by default.
- Topology reporting counts quads, tris AND ngons separately; a mesh
  with ngons/tris is never described as integral-quad topology.
"""
import math
import statistics

METRIC_DEFINITIONS_VERSION = "cycle0003-2"
NO_CORRESPONDENCE_MAX_M = 0.10
NEAR_BOUNDARY_MM = 8.0
TANGENT_DOT_MIN = 0.15
LOOP_MATCH_MAX_COST = 0.40
LOOP_AMBIGUITY_MARGIN = 0.05

REGIONS = {
    'gola_pescoco': (6, 10, 16), 'ombro': (10, 16, 26),
    'peito': (12, 19, 30), 'costas': (12, 19, 30),
    'abdomen': (12, 19, 30), 'barra_sueter': (12, 19, 30),
    'braco_superior': (10, 16, 26), 'cotovelo': (9, 15, 24),
    'antebraco': (8, 13, 22), 'punho': (6, 10, 16),
    'cintura_cos': (11, 17, 27), 'quadril': (12, 19, 30),
    'gancho': (8, 14, 24), 'coxa': (12, 19, 30),
    'joelho': (11, 17, 27), 'panturrilha': (12, 19, 30),
    'tornozelo_barra': (12, 19, 30),
}

METRIC_DEFINITIONS = {
    "version": METRIC_DEFINITIONS_VERSION,
    "unit_report": "mm",
    "unit_scene": "m (METRIC, scale_length 1.0)",
    "thickness_offset_source": "Solidify modifier of the measured object in the same copy; JSON must match it or the test fails",
    "inner_displacement_mm": "thickness_mm * (offset - 1) / 2 (offset -1 inward, 0 centred, +1 outward; verified empirically in Mixar)",
    "outer_displacement_mm": "thickness_mm * (offset + 1) / 2",
    "unsigned_distance_mm": "BVH nearest-point distance garment base vertex -> body surface, always >= 0, reported separately from sign",
    "signed_distance_mm": "+/- unsigned; sign from dot(p-nearest, body_face_normal); UNKNOWN near body boundary (<8 mm), near-tangent (|dot_unit|<0.15) or ray-parity disagreement",
    "inner_clearance_mm": "signed_base_mm + inner_displacement_mm (only for known sign; UNKNOWN samples counted separately, never in clearance stats)",
    "outer_offset_mm": "signed_base_mm + outer_displacement_mm",
    "intersection_vertex": "inner_clearance_mm < 0 with known sign",
    "intersection_faces": "BVH overlap pairs garment (base and solidified-evaluated) x body, per pose",
    "no_correspondence": "nearest body point > 100 mm",
    "boundary_edge": "exactly 1 incident face",
    "loose_edge": "0 incident faces",
    "non_manifold_edge": "3+ incident faces (disjoint from boundary)",
    "topology": "quads/tris/ngons counted separately with ngon vertex-count distribution; never 'integral quad' when tris/ngons > 0",
    "loop_classification": "normalized coords (bbox/height) + rig landmarks, one-to-one by position/orientation/dimension/distance; ambiguous/unmatched = UNKNOWN/REVIEW_REQUIRED",
    "poses": "armature pose + driven shape keys evaluated in the test copy (depsgraph); region label from rest vertex position (stable per vertex index)",
    "percentiles": "linear interpolation p5/p25/p50/p75/p95",
    "tolerance": "per-region target band REGIONS[region] = (min, target, max) mm inner clearance",
}


def percentile(sorted_values, pct):
    if not sorted_values:
        return None
    if len(sorted_values) == 1:
        return sorted_values[0]
    rank = (pct / 100.0) * (len(sorted_values) - 1)
    lo = int(math.floor(rank))
    hi = min(lo + 1, len(sorted_values) - 1)
    frac = rank - lo
    return sorted_values[lo] * (1 - frac) + sorted_values[hi] * frac


def summarize(values_mm, band=None):
    if not values_mm:
        return {"n": 0}
    s = sorted(values_mm)
    out = {
        "n": len(s),
        "min_mm": round(s[0], 3),
        "p5_mm": round(percentile(s, 5), 3),
        "p25_mm": round(percentile(s, 25), 3),
        "mediana_mm": round(percentile(s, 50), 3),
        "media_mm": round(statistics.mean(s), 3),
        "p75_mm": round(percentile(s, 75), 3),
        "p95_mm": round(percentile(s, 95), 3),
        "max_mm": round(s[-1], 3),
        "intersecoes_vertices": sum(1 for v in s if v < 0),
    }
    if band is not None:
        lo, alvo, hi = band
        out["faixa_alvo_mm"] = [lo, alvo, hi]
        out["tolerancia_mm"] = [lo, hi]
        out["pct_na_faixa"] = round(100.0 * sum(1 for v in s if lo <= v <= hi) / len(s), 2)
        out["pct_abaixo_min"] = round(100.0 * sum(1 for v in s if v < lo) / len(s), 2)
        out["pct_acima_max"] = round(100.0 * sum(1 for v in s if v > hi) / len(s), 2)
    return out


# --- item 3: thickness/offset straight from the modifier -------------------
def solidify_effective(thickness_m, offset):
    """Effective fabric values from the modifier itself (never hardcoded)."""
    t_mm = float(thickness_m) * 1000.0
    off = float(offset)
    return {
        "thickness_mm": round(t_mm, 6),
        "offset": round(off, 6),
        "inner_displacement_mm": round(t_mm * (off - 1.0) / 2.0, 6),
        "outer_displacement_mm": round(t_mm * (off + 1.0) / 2.0, 6),
        "source": "solidify_modifier_of_measured_object",
    }


def clearance_from_signed(signed_base_mm, thickness_mm, offset):
    return signed_base_mm + thickness_mm * (offset - 1.0) / 2.0


def assert_modifier_matches_json(report_piece, thickness_m, offset):
    """Fail loudly if JSON thickness/offset diverge from the modifier."""
    eff = solidify_effective(thickness_m, offset)
    rep = report_piece.get("solidify_efetivo") or {}
    if abs(rep.get("thickness_mm", -1) - eff["thickness_mm"]) > 1e-4:
        raise ValueError(
            f"JSON thickness {rep.get('thickness_mm')} mm diverges from "
            f"modifier {eff['thickness_mm']} mm")
    if abs(rep.get("offset", 999) - eff["offset"]) > 1e-6:
        raise ValueError(
            f"JSON offset {rep.get('offset')} diverges from modifier {eff['offset']}")
    if abs(report_piece.get("espessura_tecido_mm", -1) - eff["thickness_mm"]) > 1e-4:
        raise ValueError("espessura_tecido_mm diverges from modifier thickness")
    return eff


# --- item 5: robust sign ----------------------------------------------------
def ray_parity_inside(hit_counts):
    """Majority vote over ray directions; None when no majority."""
    votes = [c % 2 == 1 for c in hit_counts if c is not None]
    if not votes:
        return None
    inside = sum(votes)
    if inside * 2 == len(votes):
        return None
    return inside * 2 > len(votes)


def classify_sign(unsigned_mm, dot_unit, dist_to_boundary_mm=None,
                  parity_inside=None):
    """Return (label, reason): OUTSIDE / INSIDE / UNKNOWN.
    dot_unit = dot(normalize(p-nearest), body_face_normal)."""
    if dist_to_boundary_mm is not None and dist_to_boundary_mm < NEAR_BOUNDARY_MM:
        return "UNKNOWN", "perto_de_borda_do_corpo"
    if abs(dot_unit) < TANGENT_DOT_MIN:
        return "UNKNOWN", "direcao_quase_tangente_a_face"
    label = "OUTSIDE" if dot_unit > 0 else "INSIDE"
    if parity_inside is not None:
        if parity_inside and label == "OUTSIDE":
            return "UNKNOWN", "ray_parity_discorda_da_normal"
        if not parity_inside and label == "INSIDE":
            return "UNKNOWN", "ray_parity_discorda_da_normal"
    return label, "normal_e_parity_concordam" if parity_inside is not None else "normal"


def body_normal_sanity(edge_face_counts, opposite_pairs, total_faces,
                       inward_vs_centroid):
    """Sanity summary; does not fix anything, only reports trust level."""
    boundary = sum(1 for c in edge_face_counts if c == 1)
    nonmanifold = sum(1 for c in edge_face_counts if c > 2)
    return {
        "faces": total_faces,
        "boundary_edges_1face": boundary,
        "non_manifold_edges_3plus_faces": nonmanifold,
        "opposite_normal_adjacent_pairs": opposite_pairs,
        "faces_normal_pointing_toward_body_centroid": inward_vs_centroid,
        "pct_faces_inward_vs_centroid": round(
            100.0 * inward_vs_centroid / max(total_faces, 1), 2),
        "sign_trust": ("REDUZIDA: corpo aberto/non-manifold ou normais "
                       "inconsistentes; sinal perto de bordas = UNKNOWN"
                       if (boundary or nonmanifold or opposite_pairs)
                       else "OK: malha fechada e normais consistentes"),
    }


# --- item 6: normalized landmark loop classification ------------------------
def normalize_point(p, bbox_min, bbox_size):
    return [round((p[i] - bbox_min[i]) / bbox_size[i], 4) if bbox_size[i] else 0.0
            for i in range(3)]


def _dist(a, b):
    return math.sqrt(sum((a[i] - b[i]) ** 2 for i in range(3)))


def _unit(v):
    n = math.sqrt(sum(x * x for x in v)) or 1.0
    return [x / n for x in v]


def loop_match_cost(loop, landmark, height_m):
    """Cost from normalized position, orientation, dimension, distance."""
    pos_norm = _dist(loop['centroid'], landmark['position']) / max(height_m, 1e-9)
    ln, mn = _unit(loop.get('normal') or [0, 0, 1]), _unit(landmark.get('normal') or [0, 0, 1])
    orient = 1.0 - abs(sum(ln[i] * mn[i] for i in range(3)))
    diag = math.sqrt(sum(s * s for s in loop['bbox_size_m']))
    expected = landmark.get('expected_diagonal_m') or diag or 1.0
    dim = abs(math.log(max(diag, 1e-9) / max(expected, 1e-9)))
    cost = pos_norm + 0.25 * orient + 0.25 * dim
    return cost, {
        "distancia_landmark_m": round(_dist(loop['centroid'], landmark['position']), 4),
        "distancia_normalizada_altura": round(pos_norm, 4),
        "orientacao_1_menos_abs_dot": round(orient, 4),
        "dimensao_log_ratio": round(dim, 4),
        "diagonal_loop_m": round(diag, 4),
        "diagonal_esperada_m": round(expected, 4),
    }


def classify_boundary_loops_v2(loops, landmarks, bbox_min, bbox_size, height_m):
    """One-to-one greedy assignment loop<->landmark by global cost.
    Ambiguous (2nd landmark within margin) or costly matches and any
    unmatched loop become UNKNOWN/REVIEW_REQUIRED, not intentional."""
    scored = []
    for li, loop in enumerate(loops):
        per = []
        for name, lm in landmarks.items():
            cost, detail = loop_match_cost(loop, lm, height_m)
            per.append((cost, name, detail))
        per.sort(key=lambda t: t[0])
        scored.append(per)
    # global greedy over ALL (loop, landmark) pairs, cheapest first
    all_pairs = sorted((cost, li, name)
                         for li, per in enumerate(scored)
                         for cost, name, _ in per)
    assigned_loop, assigned_lm = {}, set()
    for cost, li, name in all_pairs:
        if li in assigned_loop or name in assigned_lm:
            continue
        assigned_loop[li] = (name, cost)
        assigned_lm.add(name)
    labelled = []
    for li, loop in enumerate(loops):
        per = scored[li]
        best_cost, best_name, best_detail = per[0]
        second_cost = per[1][0] if len(per) > 1 else None
        ambiguous = (second_cost is not None
                     and second_cost - best_cost < LOOP_AMBIGUITY_MARGIN)
        name, cost = assigned_loop.get(li, (None, None))
        if name is None:
            label, intentional, status = 'UNKNOWN', False, 'REVIEW_REQUIRED_sem_landmark_livre'
        elif cost > LOOP_MATCH_MAX_COST:
            label, intentional, status = 'UNKNOWN', False, 'REVIEW_REQUIRED_custo_alto'
        elif ambiguous and name == best_name:
            label, intentional, status = 'UNKNOWN', False, 'REVIEW_REQUIRED_ambiguo'
        else:
            label, intentional, status = name, True, 'MATCH_UM_PARA_UM'
        detail = dict(best_detail)
        detail.update({"custo_match": round(cost, 4) if cost is not None else None,
                       "custo_segundo_landmark": round(second_cost, 4) if second_cost is not None else None,
                       "landmark_mais_proximo": best_name})
        labelled.append({**loop,
                         'centroid_normalizado_bbox': normalize_point(
                             loop['centroid'], bbox_min, bbox_size),
                         'centroid_altura_normalizada': round(
                             (loop['centroid'][2] - bbox_min[2]) / max(height_m, 1e-9), 4),
                         'classificacao': label,
                         'intencional': intentional,
                         'status': status,
                         'match': detail})
    missing = [n for n in landmarks if n not in assigned_lm]
    return labelled, missing


# backwards-compatible name (v1 absolute-coordinate logic removed)
classify_boundary_loops = classify_boundary_loops_v2
