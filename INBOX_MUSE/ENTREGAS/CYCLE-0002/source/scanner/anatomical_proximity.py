"""MWBS anatomical proximity scanner (CYCLE-0002).

Separate, non-destructive measurement module. It complements the existing
MixarVarredura topology/vertex-group analyzer; it does not replace it and it
never moves, deletes or rebuilds geometry. No automatic correction is
promised or performed: output is measurement only.

Metric definitions (versioned; see METRIC_DEFINITIONS):
- signed distance: BVH nearest point on the body surface; sign from
  dot(garment_point - nearest_point, body_face_normal). Positive = outside
  the skin, negative = inside the skin. Unit: millimetres in reports,
  metres internally (scene unit METRIC, scale_length 1.0).
- base surface: garment mesh vertices before Solidify (mid-thickness
  surface in the v72 construction).
- inner clearance: signed_base - thickness/2 (Solidify offset 0, centred).
  Fabric thickness is reported separately and is NOT part of the clearance.
- outer offset: signed_base + thickness/2.
- intersection (vertex): inner clearance < 0.
- intersection (faces): BVH overlap pairs garment-base x body.
- no correspondence: nearest body point farther than
  NO_CORRESPONDENCE_MAX_M, or body normal facing away from the garment
  vertex normal (dot <= 0) while distance > tolerance band max.
- boundary edge: edge used by exactly 1 face. loose edge: 0 faces.
  non-manifold edge: 3+ faces. These three are disjoint by construction;
  a boundary edge is NOT counted as non-manifold here (some UI statistics
  merge them, which caused the 136/144 discrepancy in CYCLE-0001 audit).
- opposite normals: adjacent faces sharing an edge whose face normals have
  dot < 0.
"""
import math
import statistics

METRIC_DEFINITIONS_VERSION = "cycle0002-1"
NO_CORRESPONDENCE_MAX_M = 0.10

# Target inner-clearance band per region, mm: (min, target, max).
# Carried from Fit v72 (fit_v72_common.REGIONS); tolerance = band.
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
    "signed_distance": "BVH nearest on body; sign=dot(p-nearest, body_normal); +outside skin, -inside",
    "inner_clearance_mm": "signed_base_mm - thickness_mm/2 (Solidify offset 0)",
    "outer_offset_mm": "signed_base_mm + thickness_mm/2",
    "thickness": "Solidify modifier thickness, reported separately from clearance",
    "intersection_vertex": "inner_clearance_mm < 0",
    "intersection_faces": "BVH overlap pairs garment base mesh x body mesh",
    "no_correspondence": "nearest > 100 mm, or body normal dot garment normal <= 0 beyond band max",
    "boundary_edge": "exactly 1 incident face (intentional openings live here)",
    "loose_edge": "0 incident faces",
    "non_manifold_edge": "3+ incident faces (disjoint from boundary)",
    "opposite_normals": "adjacent faces sharing an edge with normal dot < 0",
    "percentiles": "linear interpolation (statistics.quantiles, n=100) p5/p25/p50/p75/p95",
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
    """values: inner-clearance samples in mm."""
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


def classify_boundary_loops(loops, kind):
    """loops: list of dicts {edges, centroid(x,y,z), bbox_size}.
    Returns each loop labelled intentional (named opening) or accidental.
    Intentional openings: sweater = gola, punho L/R, barra;
    pants = cintura/cos, barra perna L/R. Anything else (extra loop,
    tiny loop, loop in gancho/interior) is accidental until proven.
    """
    expected = {
        'sueter': ['gola', 'punho_L', 'punho_R', 'barra_sueter'],
        'calca': ['cintura_cos', 'barra_perna_L', 'barra_perna_R'],
    }[kind]
    labelled = []
    used = set()
    for loop in sorted(loops, key=lambda l: -l['edges']):
        cx, cy, cz = loop['centroid']
        label = None
        if kind == 'sueter':
            if cz > 1.50 and abs(cx) < 0.14:
                label = 'gola'
            elif abs(cx) > 0.45:  # punho em rest/T-pose: x lateral alto
                label = 'punho_L' if cx > 0 else 'punho_R'
            elif cz < 1.10 and abs(cx) < 0.30:
                label = 'barra_sueter'
        else:
            if cz > 0.95:
                label = 'cintura_cos'
            elif cz < 0.25:
                label = 'barra_perna_L' if cx > 0 else 'barra_perna_R'
        intentional = label is not None and label in expected and label not in used
        if intentional:
            used.add(label)
        labelled.append({**loop, 'classificacao': label or 'sem_classificacao',
                         'intencional': bool(intentional)})
    missing = [e for e in expected if e not in used]
    return labelled, missing
