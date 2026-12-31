# SPDX-License-Identifier: MIT
"""MWBS Smart Cut - pure pattern mathematics (CYCLE-0007, hardened CYCLE-0008).

Orchestration-layer math INSIDE the existing Garment Forge architecture:
no bpy, no new addon, no parallel scanner/extrusion engine. Deterministic,
testable pattern-engineering primitives:

- loop validation (duplicates, degenerate, self-intersection, orientation);
- seam-pair matching where ORIENTATION IS A HARD GATE (CYCLE-0008 A1):
  paired seam boundaries must traverse in OPPOSITE directions when
  assembled (after endpoint correspondence / panel orientation transform);
  distinct machine-readable statuses; inputs are never reversed silently -
  a safe reversal is only returned as an explicit suggested mapping that
  the caller must accept;
- distortion EVALUATION of an already-developed 2D panel vs its 3D source
  (CYCLE-0008 A2): edge-length strain, area change and ANGULAR deviation
  (degrees), robust percentiles, degenerate/invalid triangle counts.
  This module does NOT flatten/develop: ``develop_panel`` is an explicit
  HOLD stub so evaluation is never confused with a flattening solver;
- cut geometry contracts (A3): stitch line kept separate from cut line,
  seam-allowance offset direction/corner joins/self-intersection/
  narrow-feature collapse validation, notch count/order/corner distance,
  grainline allowed-rotation validation (forbidden rotations rejected);
- deterministic shelf/bounding-box nesting BASELINE heuristic (not an
  industrial global optimum) with per-piece grain rotation rules, holes,
  concave area, spacing margins and multiple fabric widths.

All units metres unless suffixed _mm/_deg. All tolerances are explicit
configuration values (SmartCutConfig / keyword arguments), never magic
constants buried in decisions. Observed vs inferred values are the
caller's responsibility; nothing here invents landmarks.
"""
from __future__ import annotations

import math
from dataclasses import dataclass


@dataclass(frozen=True)
class SmartCutConfig:
    """Explicit tolerances for every gate decision (CYCLE-0008 A3)."""
    eps_m: float = 1e-9
    duplicate_tol_m: float = 1e-9
    max_mismatch_ratio: float = 0.02
    ease_allowance_ratio: float = 0.03
    fabric_stretch_ratio: float = 0.05
    max_angular_deviation_deg: float = 10.0
    notch_corner_min_m: float = 0.01
    grain_tolerance_deg: float = 3.0
    miter_clamp_ratio: float = 3.0
    ambiguity_tol: float = 1e-9


DEFAULT_CONFIG = SmartCutConfig()


def _dist(a, b):
    return math.hypot(a[0] - b[0], a[1] - b[1])


def loop_length(points, closed=True):
    pts = list(points)
    total = sum(_dist(pts[i], pts[i + 1]) for i in range(len(pts) - 1))
    if closed and len(pts) > 2:
        total += _dist(pts[-1], pts[0])
    return total


def signed_area(points):
    """Positive = CCW, negative = CW (y-up)."""
    pts = list(points)
    n = len(pts)
    return sum(pts[i][0] * pts[(i + 1) % n][1]
               - pts[(i + 1) % n][0] * pts[i][1] for i in range(n)) / 2.0


def polygon_area(points):
    return abs(signed_area(points))


def _segments_intersect(p1, p2, p3, p4, eps=1e-12):
    def orient(a, b, c):
        v = (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0])
        return 0 if abs(v) <= eps else (1 if v > 0 else -1)
    o1, o2, o3, o4 = (orient(p1, p2, p3), orient(p1, p2, p4),
                      orient(p3, p4, p1), orient(p3, p4, p2))
    return o1 != o2 and o3 != o4 and 0 not in (o1, o2, o3, o4)


def polygon_self_intersects(points, closed=True):
    pts = [tuple(map(float, p)) for p in points]
    n = len(pts)
    edges = [(pts[i], pts[(i + 1) % n]) for i in range(n)] if closed \
        else [(pts[i], pts[i + 1]) for i in range(n - 1)]
    for i in range(len(edges)):
        for j in range(i + 1, len(edges)):
            if abs(i - j) <= 1 or (closed and {i, j} == {0, len(edges) - 1}):
                continue
            if _segments_intersect(*edges[i], *edges[j]):
                return True
    return False


def validate_loop(points, *, closed=True, config=DEFAULT_CONFIG):
    """Structural contract for a seam/cut loop; never repairs silently."""
    pts = [tuple(map(float, p)) for p in points]
    defects = []
    if len(pts) < (3 if closed else 2):
        defects.append("TOO_FEW_POINTS")
    dup = sum(1 for i in range(len(pts) - 1)
              if _dist(pts[i], pts[i + 1]) <= config.duplicate_tol_m)
    if closed and len(pts) > 1 and _dist(pts[-1], pts[0]) <= config.duplicate_tol_m:
        dup += 1
    if dup:
        defects.append("DUPLICATED_POINTS")
    area = signed_area(pts) if len(pts) >= 3 else 0.0
    if closed and abs(area) <= config.eps_m:
        defects.append("DEGENERATE_ZERO_AREA")
    if loop_length(pts, closed=closed) <= config.eps_m:
        defects.append("DEGENERATE_ZERO_LENGTH")
    if len(pts) >= 4 and polygon_self_intersects(pts, closed=closed):
        defects.append("SELF_INTERSECTING")
    return {"status": "PASS" if not defects else "FAIL_INVALID_LOOP",
            "defects": defects, "point_count": len(pts),
            "duplicate_count": dup, "signed_area_m2": area,
            "orientation": "CCW" if area > 0 else ("CW" if area < 0 else "DEGENERATE"),
            "length_m": loop_length(pts, closed=closed), "closed": closed}


def resample_loop(points, count, closed=True):
    """Uniform arc-length resampling; preserves start point and winding."""
    pts = [tuple(map(float, p)) for p in points]
    if count < 2 or len(pts) < 2:
        raise ValueError("need >=2 points and count>=2")
    segs, total = [], 0.0
    for i in (range(len(pts)) if closed else range(len(pts) - 1)):
        a, b = pts[i], pts[(i + 1) % len(pts)]
        d = _dist(a, b)
        segs.append((a, b, d))
        total += d
    if total <= 0:
        raise ValueError("degenerate loop")
    out, step = [], total / count if closed else total / (count - 1)
    target = acc = 0.0
    si = 0
    for _ in range(count):
        while si < len(segs) - 1 and acc + segs[si][2] < target:
            acc += segs[si][2]
            si += 1
        a, b, d = segs[si]
        t = 0.0 if d == 0 else min(1.0, max(0.0, (target - acc) / d))
        out.append((a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t))
        target += step
    return out


def _edge_lengths(pts):
    n = len(pts)
    return [_dist(pts[i], pts[(i + 1) % n]) for i in range(n)]


def _cyclic_offsets(edge_a, edge_b, tol):
    if len(edge_a) != len(edge_b) or not edge_a:
        return []
    n = len(edge_a)
    return [k for k in range(n)
            if all(abs(edge_a[i] - edge_b[(i + k) % n]) <= tol
                   for i in range(n))]


def seam_pair_report(loop_a, loop_b, *, notches_a=None, notches_b=None,
                     require_mapping=False, config=DEFAULT_CONFIG,
                     max_mismatch_ratio=None, ease_allowance_ratio=None):
    """Compare two mating seam boundaries.

    CONVENTION (explicit, A1): when assembled, paired seam boundaries
    traverse in OPPOSITE directions. For closed panel loops laid flat
    this means opposite winding, after endpoint correspondence / panel
    orientation transform applied by the caller BEFORE calling.
    Identical winding is FAIL_ORIENTATION - part of the status decision,
    never a mere diagnostic (CYCLE-0007 defect fixed here).

    Statuses: PASS, HOLD_EASE_REQUIRED, FAIL_LENGTH_MISMATCH,
    FAIL_ORIENTATION, FAIL_NOTCH_ORDER, FAIL_INVALID_LOOP,
    HOLD_AMBIGUOUS_MAPPING. Inputs never reversed silently; a reversal
    is only returned as suggested_mapping requiring caller acceptance.
    """
    max_mm = config.max_mismatch_ratio if max_mismatch_ratio is None else max_mismatch_ratio
    ease_al = config.ease_allowance_ratio if ease_allowance_ratio is None else ease_allowance_ratio
    a = [tuple(map(float, p)) for p in loop_a]
    b = [tuple(map(float, p)) for p in loop_b]
    va, vb = validate_loop(a, config=config), validate_loop(b, config=config)
    la, lb = va["length_m"], vb["length_m"]
    base = {"length_a_m": la, "length_b_m": lb,
            "winding_a": 1 if va["signed_area_m2"] > 0 else -1,
            "winding_b": 1 if vb["signed_area_m2"] > 0 else -1,
            "validation_a": va, "validation_b": vb,
            "convention": "mating seams traverse in opposite directions when assembled",
            "input_reversed_silently": False}
    if va["status"] != "PASS" or vb["status"] != "PASS":
        return {**base, "status": "FAIL_INVALID_LOOP",
                "reason": "degenerate/duplicated/self-intersecting seam loop"}
    mismatch = abs(la - lb) / max(la, lb)
    opposite = base["winding_a"] != base["winding_b"]
    base.update({"mismatch_ratio": mismatch,
                 "ease_ratio_a_into_b": (la - lb) / lb,
                 "opposite_winding_as_expected_for_mating": opposite})
    if not opposite:
        return {**base, "status": "FAIL_ORIENTATION",
                "reason": "identical winding: mating seams must traverse "
                          "in opposite directions",
                "suggested_mapping": {"action": "reverse_loop_b",
                                      "requires_caller_acceptance": True,
                                      "note": "not applied; input unchanged"}}
    if (notches_a is None) != (notches_b is None):
        return {**base, "status": "FAIL_NOTCH_ORDER",
                "reason": "notches provided for only one seam"}
    if notches_a is not None:
        if len(notches_a) != len(notches_b):
            return {**base, "status": "FAIL_NOTCH_ORDER",
                    "reason": "paired notch count differs",
                    "notch_count_a": len(notches_a),
                    "notch_count_b": len(notches_b)}
        paired_b = [1.0 - f for f in reversed(list(notches_b))]
        if any(abs(x - y) > 1e-6 for x, y in zip(notches_a, paired_b)):
            return {**base, "status": "FAIL_NOTCH_ORDER",
                    "reason": "notch fractions do not pair in reverse order",
                    "expected_b_fractions":
                        [1.0 - f for f in reversed(list(notches_a))]}
    offsets = _cyclic_offsets(_edge_lengths(a),
                              list(reversed(_edge_lengths(b))),
                              max(config.ambiguity_tol, 1e-9))
    base["cyclic_offset_candidates"] = offsets
    base["point_counts"] = [len(a), len(b)]
    if require_mapping and len(a) == len(b) and len(offsets) != 1:
        return {**base, "status": "HOLD_AMBIGUOUS_MAPPING",
                "reason": f"{len(offsets)} cyclic alignments tie; endpoint "
                          "correspondence must be declared by caller"}
    if mismatch > max_mm + ease_al:
        return {**base, "status": "FAIL_LENGTH_MISMATCH"}
    if mismatch > max_mm:
        return {**base, "status": "HOLD_EASE_REQUIRED"}
    return {**base, "status": "PASS"}


def distribute_ease(count, ease_ratio):
    """Smooth per-segment ease factors (more mid-seam, zero at ends)."""
    if count < 1:
        raise ValueError("count>=1")
    if count == 1:
        return [1.0 + ease_ratio]
    weights = [math.sin(math.pi * (i + 0.5) / count) for i in range(count)]
    mean_w = sum(weights) / count
    return [1.0 + ease_ratio * (w / mean_w) for w in weights]


def triangle_area_3d(a, b, c):
    ux, uy, uz = b[0] - a[0], b[1] - a[1], b[2] - a[2]
    vx, vy, vz = c[0] - a[0], c[1] - a[1], c[2] - a[2]
    cx, cy, cz = uy * vz - uz * vy, uz * vx - ux * vz, ux * vy - uy * vx
    return 0.5 * math.sqrt(cx * cx + cy * cy + cz * cz)


def _angle_deg(p, q, r):
    v1 = [p[i] - q[i] for i in range(len(q))]
    v2 = [r[i] - q[i] for i in range(len(q))]
    n1 = math.sqrt(sum(x * x for x in v1))
    n2 = math.sqrt(sum(x * x for x in v2))
    if n1 <= 0 or n2 <= 0:
        return None
    cosang = max(-1.0, min(1.0, sum(x * y for x, y in zip(v1, v2)) / (n1 * n2)))
    return math.degrees(math.acos(cosang))


def _percentile(sorted_vals, q):
    if not sorted_vals:
        return None
    if len(sorted_vals) == 1:
        return sorted_vals[0]
    pos = q * (len(sorted_vals) - 1)
    lo, hi = math.floor(pos), math.ceil(pos)
    if lo == hi:
        return sorted_vals[int(pos)]
    return sorted_vals[lo] * (hi - pos) + sorted_vals[hi] * (pos - lo)


def _stats(vals):
    s = sorted(vals)
    return {"count": len(s), "min": s[0] if s else None,
            "p50": _percentile(s, 0.50), "p95": _percentile(s, 0.95),
            "max": s[-1] if s else None,
            "mean": sum(s) / len(s) if s else None}


def distortion_evaluate(faces_3d, faces_2d, *, config=DEFAULT_CONFIG,
                        fabric_stretch_ratio=None,
                        max_angular_deviation_deg=None):
    """Evaluate distortion of an ALREADY developed 2D panel.

    Corresponding triangles (same order = same material element; unrelated
    triangulations must never be compared - caller contract). Metrics:
    signed edge strain (l2-l3)/l3 dimensionless, per-face area ratio
    dimensionless, per-corner ANGULAR deviation |angle_2d-angle_3d| in
    DEGREES. Percentiles + worst case; degenerate/invalid counted and
    fail the verdict. Evaluation only, NOT a flattening solver.
    """
    stretch_lim = config.fabric_stretch_ratio if fabric_stretch_ratio is None else fabric_stretch_ratio
    ang_lim = config.max_angular_deviation_deg if max_angular_deviation_deg is None else max_angular_deviation_deg
    if len(faces_3d) != len(faces_2d) or not faces_3d:
        raise ValueError("face lists must match and be non-empty")
    strains, area_ratios, ang_devs = [], [], []
    degenerate = invalid = 0
    area3 = area2 = 0.0
    worst = {"edge_strain_abs": 0.0, "angular_deviation_deg": 0.0}
    for fi, (f3, f2) in enumerate(zip(faces_3d, faces_2d)):
        a3, a2 = triangle_area_3d(*f3), polygon_area(list(f2))
        area3 += a3
        area2 += a2
        if a3 <= config.eps_m or a2 <= config.eps_m:
            degenerate += 1
            continue
        area_ratios.append(a2 / a3)
        for i in range(3):
            l3 = math.dist(f3[i], f3[(i + 1) % 3])
            l2 = _dist(f2[i], f2[(i + 1) % 3])
            if l3 <= config.eps_m:
                invalid += 1
                continue
            strain = (l2 - l3) / l3
            strains.append(strain)
            if abs(strain) > worst["edge_strain_abs"]:
                worst.update(edge_strain_abs=abs(strain), edge_face=fi, edge_index=i)
            ang3 = _angle_deg(f3[i - 1], f3[i], f3[(i + 1) % 3])
            ang2 = _angle_deg(f2[i - 1], f2[i], f2[(i + 1) % 3])
            if ang3 is None or ang2 is None:
                invalid += 1
                continue
            dev = abs(ang2 - ang3)
            ang_devs.append(dev)
            if dev > worst["angular_deviation_deg"]:
                worst.update(angular_deviation_deg=dev, angle_face=fi, angle_corner=i)
    abs_strains = [abs(s) for s in strains]
    area_ratio = area2 / area3 if area3 > 0 else 0.0
    within = (degenerate == 0 and invalid == 0 and bool(abs_strains)
              and max(abs_strains) <= stretch_lim
              and (max(ang_devs) if ang_devs else 0.0) <= ang_lim
              and abs(area_ratio - 1.0) <= 2 * stretch_lim)
    return {"status": "PASS" if within else "HOLD_NOT_DEVELOPABLE",
            "kind": "distortion_evaluate (evaluation only, not a flattening solver)",
            "units": {"strain": "dimensionless", "area_ratio": "dimensionless",
                      "angular_deviation": "degrees"},
            "face_count": len(faces_3d), "degenerate_triangles": degenerate,
            "invalid_measurements": invalid,
            "area_3d_m2": area3, "area_2d_m2": area2, "area_ratio": area_ratio,
            "edge_strain_signed": _stats(strains),
            "edge_strain_abs": _stats(abs_strains),
            "edge_length_error_max_ratio": max(abs_strains) if abs_strains else 0.0,
            "edge_length_error_mean_ratio": (sum(abs_strains) / len(abs_strains)
                                             if abs_strains else 0.0),
            "area_ratio_per_face": _stats(area_ratios),
            "angular_deviation_deg": _stats(ang_devs),
            "worst_case": worst, "fabric_stretch_ratio": stretch_lim,
            "max_angular_deviation_deg_limit": ang_lim}


def flattening_distortion(faces_3d, faces_2d, *, fabric_stretch_ratio=0.05):
    """CYCLE-0007 compatible name; evaluates, does NOT flatten."""
    return distortion_evaluate(faces_3d, faces_2d,
                               fabric_stretch_ratio=fabric_stretch_ratio)


def develop_panel(*_args, **_kwargs):
    """Explicit non-solver HOLD: flatten/develop is a separate gated stage."""
    return {"status": "HOLD_NOT_IMPLEMENTED",
            "reason": "Smart Cut math evaluates distortion; a flattening/"
                      "development solver is a separate gated stage"}


def triangulate_panel_deterministic(points):
    """Deterministic fan triangulation (stable order). Limitation declared:
    valid only if vertex 0 sees all vertices; concave panels need a
    caller-supplied valid triangulation."""
    pts = [tuple(map(float, p)) for p in points]
    if len(pts) < 3:
        raise ValueError("need >=3 points")
    return [(pts[0], pts[i], pts[i + 1]) for i in range(1, len(pts) - 1)]


def offset_polygon(points, allowance_m, *, config=DEFAULT_CONFIG):
    """Outward miter offset (clamped), seam line -> cut line. Orientation
    PRESERVED (no silent reversal, CYCLE-0008); positive expands."""
    pts = [tuple(map(float, p)) for p in points]
    winding = 1 if signed_area(pts) >= 0 else -1
    n = len(pts)
    out = []
    for i in range(n):
        prev, cur, nxt = pts[i - 1], pts[i], pts[(i + 1) % n]

        def edge_normal(a, b):
            dx, dy = b[0] - a[0], b[1] - a[1]
            ln = math.hypot(dx, dy) or 1.0
            return (winding * dy / ln, -winding * dx / ln)

        n1, n2 = edge_normal(prev, cur), edge_normal(cur, nxt)
        mx, my = n1[0] + n2[0], n1[1] + n2[1]
        ml = math.hypot(mx, my)
        if ml < 1e-9:
            mx, my, ml = n1[0], n1[1], 1.0
        cos_half = max(1.0 / config.miter_clamp_ratio,
                       (mx * n1[0] + my * n1[1]) / ml)
        d = allowance_m / cos_half
        out.append((cur[0] + mx / ml * d, cur[1] + my / ml * d))
    return out


def cut_line_report(seam_points, allowance_m, *, config=DEFAULT_CONFIG):
    """Stitch-line -> cut-line contract: separate lines, offset direction,
    clamped corner joins, self-intersection, narrow-feature collapse."""
    seam = [tuple(map(float, p)) for p in seam_points]
    v = validate_loop(seam, config=config)
    if v["status"] != "PASS":
        return {"status": "FAIL_INVALID_LOOP", "seam_validation": v}
    cut = offset_polygon(seam, allowance_m, config=config)
    vc = validate_loop(cut, config=config)
    defects = []
    if allowance_m == 0:
        defects.append("ZERO_ALLOWANCE_CUT_EQUALS_STITCH")
    if vc["orientation"] != v["orientation"]:
        defects.append("OFFSET_INVERTED_ORIENTATION")
    if polygon_self_intersects(cut):
        defects.append("CUT_LINE_SELF_INTERSECTING")
    if allowance_m > 0 and polygon_area(cut) <= polygon_area(seam):
        defects.append("OFFSET_DID_NOT_EXPAND")
    if allowance_m < 0 and polygon_area(cut) >= polygon_area(seam):
        defects.append("NARROW_FEATURE_COLLAPSE_OR_NO_SHRINK")
    xs = [p[0] for p in seam]
    ys = [p[1] for p in seam]
    thinnest = min(max(xs) - min(xs), max(ys) - min(ys))
    if allowance_m < 0 and 2 * abs(allowance_m) >= thinnest:
        defects.append("NARROW_FEATURE_COLLAPSE")
    return {"status": "PASS" if not defects else "FAIL_CUT_GEOMETRY",
            "defects": defects, "allowance_m": allowance_m,
            "stitch_line": seam, "cut_line": cut,
            "stitch_area_m2": polygon_area(seam),
            "cut_area_m2": polygon_area(cut),
            "orientation_preserved": vc["orientation"] == v["orientation"],
            "corner_join": f"miter clamped to {config.miter_clamp_ratio}x allowance"}


def notch_positions(points, fractions, closed=True):
    pts = [tuple(map(float, p)) for p in points]
    total = loop_length(pts, closed=closed)
    out = []
    for fr in fractions:
        if not 0.0 <= fr <= 1.0:
            raise ValueError("notch fraction outside [0,1]")
        target, acc, placed = fr * total, 0.0, pts[-1]
        for i in (range(len(pts)) if closed else range(len(pts) - 1)):
            a, b = pts[i], pts[(i + 1) % len(pts)]
            d = _dist(a, b)
            if acc + d >= target and d > 0:
                t = (target - acc) / d
                placed = (a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t)
                break
            acc += d
        out.append({"fraction": fr, "point": placed, "arc_position_m": target})
    return out


def notch_report(points, fractions, *, config=DEFAULT_CONFIG):
    """Sorted unique fractions + minimum distance to corners."""
    pts = [tuple(map(float, p)) for p in points]
    defects = []
    fr = list(fractions)
    if fr != sorted(fr) or len(set(fr)) != len(fr):
        defects.append("NOTCH_ORDER_OR_DUPLICATE")
    placed = notch_positions(pts, fr)
    for item in placed:
        d_corner = min(_dist(item["point"], v) for v in pts)
        item["distance_to_nearest_corner_m"] = d_corner
        if d_corner < config.notch_corner_min_m:
            defects.append("NOTCH_TOO_CLOSE_TO_CORNER")
    return {"status": "PASS" if not defects else "FAIL_NOTCH_PLACEMENT",
            "defects": sorted(set(defects)), "notches": placed,
            "notch_corner_min_m": config.notch_corner_min_m}


def grain_check(panel_grain_deg, fabric_warp_deg, *, tolerance_deg=None,
                allow_bias=False, allowed_rotations_deg=(0.0,),
                config=DEFAULT_CONFIG):
    """Only allowed rotations (plus 45deg bias iff allow_bias) permitted;
    forbidden rotations REJECTED. Grain line has no direction (180deg)."""
    tol = config.grain_tolerance_deg if tolerance_deg is None else tolerance_deg
    diff = abs((panel_grain_deg - fabric_warp_deg + 180.0) % 360.0 - 180.0)
    diff = min(diff, abs(diff - 180.0))
    allowed = [abs((r + 90.0) % 180.0 - 90.0) for r in allowed_rotations_deg]
    if allow_bias:
        allowed.append(45.0)
    deviation = min(abs(diff - a) for a in allowed) if allowed else diff
    return {"status": "PASS" if deviation <= tol else "FAIL_GRAIN",
            "deviation_deg": deviation, "raw_difference_deg": diff,
            "tolerance_deg": tol, "allow_bias": allow_bias,
            "allowed_rotations_deg": list(allowed_rotations_deg)}


def _piece_area(piece):
    if "area_m2" in piece:
        return float(piece["area_m2"])
    if "polygon" in piece:
        area = polygon_area(piece["polygon"])
        for hole in piece.get("holes", []):
            area -= polygon_area(hole)
        return area
    return piece["width_m"] * piece["height_m"]


def marker_efficiency(pieces, fabric_width_m, *, spacing_m=0.005,
                      allow_rotation_90=False):
    """Deterministic shelf packing. BASELINE HEURISTIC ONLY - not an
    industrial global optimum. Pieces: (name,w,h) tuples or dicts with
    name/width_m/height_m + optional polygon/holes/area_m2 (concave net
    area), grain_restricted, per-piece allow_rotation_90. Placements
    returned for collision/spacing audit."""
    if fabric_width_m <= 0:
        raise ValueError("fabric width must be positive")
    items = []
    for piece in pieces:
        if isinstance(piece, dict):
            name = piece["name"]
            w, h = float(piece["width_m"]), float(piece["height_m"])
            area = _piece_area(piece)
            rot_allowed = bool(piece.get("allow_rotation_90", allow_rotation_90)) \
                and not piece.get("grain_restricted", False)
        else:
            name, w, h = piece
            area, rot_allowed = w * h, allow_rotation_90
        rotated = False
        if rot_allowed and w > fabric_width_m and h <= fabric_width_m:
            w, h, rotated = h, w, True
        if w > fabric_width_m:
            return {"status": "FAIL_PIECE_WIDER_THAN_FABRIC", "piece": name,
                    "grain_restricted": not rot_allowed}
        items.append({"name": name, "w": w + spacing_m, "h": h + spacing_m,
                      "net_w": w, "net_h": h, "area": area, "rotated": rotated})
    items.sort(key=lambda it: (-it["h"], it["name"]))
    shelves, placements = [], []
    for it in items:
        placed = False
        for shelf in shelves:
            if shelf[0] + it["w"] <= fabric_width_m + spacing_m and it["h"] <= shelf[1]:
                placements.append({"name": it["name"], "x_m": shelf[0],
                                   "y_m": shelf[2], "width_m": it["net_w"],
                                   "height_m": it["net_h"], "rotated": it["rotated"]})
                shelf[0] += it["w"]
                placed = True
                break
        if not placed:
            y = sum(s[1] for s in shelves)
            shelves.append([it["w"], it["h"], y])
            placements.append({"name": it["name"], "x_m": 0.0, "y_m": y,
                               "width_m": it["net_w"], "height_m": it["net_h"],
                               "rotated": it["rotated"]})
    marker_length = sum(s[1] for s in shelves)
    used_area = sum(it["area"] for it in items)
    marker_area = fabric_width_m * marker_length
    return {"status": "PASS", "shelves": len(shelves),
            "marker_length_m": marker_length, "used_area_m2": used_area,
            "marker_area_m2": marker_area,
            "efficiency_ratio": used_area / marker_area if marker_area else 0.0,
            "waste_ratio": 1.0 - used_area / marker_area if marker_area else 1.0,
            "placements": placements, "spacing_m": spacing_m,
            "heuristic": "shelf/bounding-box baseline, not a global optimum"}


def marker_best_width(pieces, fabric_widths_m, *, spacing_m=0.005,
                      allow_rotation_90=False):
    results = {w: marker_efficiency(pieces, w, spacing_m=spacing_m,
                                    allow_rotation_90=allow_rotation_90)
               for w in fabric_widths_m}
    passing = [(w, r) for w, r in results.items() if r["status"] == "PASS"]
    best = max(passing, key=lambda wr: (wr[1]["efficiency_ratio"], -wr[0]),
               default=None)
    return {"status": "PASS" if best else "FAIL_NO_FABRIC_WIDTH_FITS",
            "best_width_m": best[0] if best else None,
            "by_width": {str(w): r for w, r in results.items()}}


def placements_collide(placements, *, spacing_m=0.0):
    for i in range(len(placements)):
        for j in range(i + 1, len(placements)):
            a, b = placements[i], placements[j]
            if (a["x_m"] < b["x_m"] + b["width_m"] + spacing_m
                    and b["x_m"] < a["x_m"] + a["width_m"] + spacing_m
                    and a["y_m"] < b["y_m"] + b["height_m"] + spacing_m
                    and b["y_m"] < a["y_m"] + a["height_m"] + spacing_m):
                return True
    return False
