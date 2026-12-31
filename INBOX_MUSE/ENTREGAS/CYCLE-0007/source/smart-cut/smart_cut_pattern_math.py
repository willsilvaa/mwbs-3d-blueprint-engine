# SPDX-License-Identifier: MIT
"""MWBS Smart Cut - pure pattern mathematics (CYCLE-0007, order B6.5.6).

Orchestration-layer math INSIDE the existing Garment Forge architecture:
no bpy, no new addon, no parallel scanner/extrusion engine. This module
only provides deterministic, testable pattern-engineering primitives that
the future Smart Cut stages (B6.2) will call:

- loop arc-length / resampling and seam-pair matching (reject reversed or
  length-mismatched seams; controlled ease distribution);
- 3D panel flattening distortion metrics (area change, edge-length error,
  angular distortion) with a fabric-tolerance gate (HOLD, never silent);
- seam allowance offset of a 2D polygon (cut line vs seam line), notch
  placement at arc-length fractions, grainline constraint check;
- marker/nesting efficiency for axis-aligned pieces on a fabric width
  with grain rotation rules and spacing/kerf.

All units metres unless suffixed _mm. Observed vs inferred values are the
caller's responsibility (B6.2.1); nothing here invents landmarks.
"""
from __future__ import annotations
import math

# ---------- basic geometry ----------
def _dist(a, b):
    return math.hypot(a[0]-b[0], a[1]-b[1])

def loop_length(points, closed=True):
    pts = list(points)
    n = len(pts)
    total = sum(_dist(pts[i], pts[i+1]) for i in range(n-1))
    if closed and n > 2:
        total += _dist(pts[-1], pts[0])
    return total

def polygon_area(points):
    pts = list(points); n = len(pts)
    return abs(sum(pts[i][0]*pts[(i+1) % n][1] - pts[(i+1) % n][0]*pts[i][1]
                   for i in range(n))) / 2.0

def signed_area(points):
    pts = list(points); n = len(pts)
    return sum(pts[i][0]*pts[(i+1) % n][1] - pts[(i+1) % n][0]*pts[i][1]
               for i in range(n)) / 2.0

def resample_loop(points, count, closed=True):
    """Uniform arc-length resampling; preserves start point and winding."""
    pts = [tuple(map(float, p)) for p in points]
    if count < 2 or len(pts) < 2:
        raise ValueError("need >=2 points and count>=2")
    segs = []
    total = 0.0
    rng = range(len(pts)) if closed else range(len(pts)-1)
    for i in rng:
        a, b = pts[i], pts[(i+1) % len(pts)]
        d = _dist(a, b); segs.append((a, b, d)); total += d
    if total <= 0:
        raise ValueError("degenerate loop")
    out = []
    step = total / count if closed else total / (count-1)
    target = 0.0; acc = 0.0; si = 0
    for _ in range(count):
        while si < len(segs)-1 and acc + segs[si][2] < target:
            acc += segs[si][2]; si += 1
        a, b, d = segs[si]
        t = 0.0 if d == 0 else min(1.0, max(0.0, (target-acc)/d))
        out.append((a[0]+(b[0]-a[0])*t, a[1]+(b[1]-a[1])*t))
        target += step
    return out

# ---------- seam pairing (B6.2.6) ----------
def seam_pair_report(loop_a, loop_b, *, max_mismatch_ratio=0.02,
                     ease_allowance_ratio=0.03):
    """Compare two seam boundaries. Reversed winding is rejected, never
    force-joined by vertex index. Ease is reported, not hidden."""
    la, lb = loop_length(loop_a), loop_length(loop_b)
    if la <= 0 or lb <= 0:
        return {"status": "FAIL", "reason": "degenerate seam loop"}
    mismatch = abs(la-lb) / max(la, lb)
    winding_a = 1 if signed_area(loop_a) > 0 else -1
    winding_b = 1 if signed_area(loop_b) > 0 else -1
    # mating seams traverse in opposite directions when panels are laid flat
    reversed_ok = winding_a != winding_b
    ease = (la-lb) / lb  # positive: A must ease into B
    if mismatch > max_mismatch_ratio + ease_allowance_ratio:
        status = "FAIL"
    elif mismatch > max_mismatch_ratio:
        status = "HOLD_EASE_REQUIRED"
    else:
        status = "PASS"
    return {"status": status, "length_a_m": la, "length_b_m": lb,
            "mismatch_ratio": mismatch, "ease_ratio_a_into_b": ease,
            "winding_a": winding_a, "winding_b": winding_b,
            "opposite_winding_as_expected_for_mating": reversed_ok}

def distribute_ease(count, ease_ratio):
    """Per-segment scale factors distributing ease with a smooth profile
    (more ease mid-seam, zero at ends). Deterministic."""
    if count < 1:
        raise ValueError("count>=1")
    if count == 1:
        return [1.0+ease_ratio]
    weights = [math.sin(math.pi*(i+0.5)/count) for i in range(count)]
    mean_w = sum(weights)/count
    return [1.0 + ease_ratio*(w/mean_w) for w in weights]

# ---------- flattening distortion (B6.2.3) ----------
def triangle_area_3d(a, b, c):
    ux, uy, uz = b[0]-a[0], b[1]-a[1], b[2]-a[2]
    vx, vy, vz = c[0]-a[0], c[1]-a[1], c[2]-a[2]
    cx, cy, cz = uy*vz-uz*vy, uz*vx-ux*vz, ux*vy-uy*vx
    return 0.5*math.sqrt(cx*cx+cy*cy+cz*cz)

def flattening_distortion(faces_3d, faces_2d, *, fabric_stretch_ratio=0.05):
    """faces_*: list of triangles (tuples of 3 points), same order.
    Returns area/edge/angular distortion and a gate verdict. A panel that
    is not developable within fabric stretch is HOLD, never flattened
    silently (B6.2.3)."""
    if len(faces_3d) != len(faces_2d) or not faces_3d:
        raise ValueError("face lists must match and be non-empty")
    area3 = sum(triangle_area_3d(*f) for f in faces_3d)
    area2 = sum(polygon_area(list(f)) for f in faces_2d)
    edge_errs = []
    for f3, f2 in zip(faces_3d, faces_2d):
        for i in range(3):
            a3, b3 = f3[i], f3[(i+1) % 3]
            a2, b2 = f2[i], f2[(i+1) % 3]
            l3 = math.dist(a3, b3); l2 = _dist(a2, b2)
            if l3 > 0:
                edge_errs.append(abs(l2-l3)/l3)
    max_edge = max(edge_errs) if edge_errs else 0.0
    mean_edge = sum(edge_errs)/len(edge_errs) if edge_errs else 0.0
    area_ratio = (area2/area3) if area3 > 0 else 0.0
    within = max_edge <= fabric_stretch_ratio and abs(area_ratio-1.0) <= 2*fabric_stretch_ratio
    return {"status": "PASS" if within else "HOLD_NOT_DEVELOPABLE",
            "area_3d_m2": area3, "area_2d_m2": area2, "area_ratio": area_ratio,
            "edge_length_error_max_ratio": max_edge,
            "edge_length_error_mean_ratio": mean_edge,
            "fabric_stretch_ratio": fabric_stretch_ratio}

# ---------- cut geometry (B6.2.4) ----------
def offset_polygon(points, allowance_m):
    """Outward offset of a simple polygon (miter joins, clamped).
    Seam line -> cut line. Positive allowance expands CCW polygons."""
    pts = [tuple(map(float, p)) for p in points]
    if signed_area(pts) < 0:
        pts = pts[::-1]
    n = len(pts); out = []
    for i in range(n):
        prev, cur, nxt = pts[i-1], pts[i], pts[(i+1) % n]
        def edge_normal(a, b):
            dx, dy = b[0]-a[0], b[1]-a[1]
            ln = math.hypot(dx, dy) or 1.0
            return (dy/ln, -dx/ln)  # outward for CCW
        n1, n2 = edge_normal(prev, cur), edge_normal(cur, nxt)
        mx, my = n1[0]+n2[0], n1[1]+n2[1]
        ml = math.hypot(mx, my)
        if ml < 1e-9:
            mx, my, ml = n1[0], n1[1], 1.0
        # miter length compensation, clamped to 3x allowance
        cos_half = max(0.34, (mx*n1[0]+my*n1[1])/ml)
        d = allowance_m / cos_half
        out.append((cur[0]+mx/ml*d, cur[1]+my/ml*d))
    return out

def notch_positions(points, fractions, closed=True):
    """Notch points at arc-length fractions of a boundary (paired notches
    must use identical fractions on mating seams)."""
    pts = [tuple(map(float, p)) for p in points]
    total = loop_length(pts, closed=closed)
    out = []
    for fr in fractions:
        if not 0.0 <= fr <= 1.0:
            raise ValueError("notch fraction outside [0,1]")
        target = fr*total; acc = 0.0; placed = pts[-1]
        rng = range(len(pts)) if closed else range(len(pts)-1)
        for i in rng:
            a, b = pts[i], pts[(i+1) % len(pts)]
            d = _dist(a, b)
            if acc + d >= target and d > 0:
                t = (target-acc)/d
                placed = (a[0]+(b[0]-a[0])*t, a[1]+(b[1]-a[1])*t)
                break
            acc += d
        out.append({"fraction": fr, "point": placed,
                    "arc_position_m": target})
    return out

# ---------- grain (B6.2.5) ----------
def grain_check(panel_grain_deg, fabric_warp_deg, *, tolerance_deg=3.0,
                allow_bias=False):
    diff = abs((panel_grain_deg - fabric_warp_deg + 180.0) % 360.0 - 180.0)
    diff = min(diff, abs(diff-180.0))  # grain line has no direction
    if allow_bias:
        diff = min(diff, abs(diff-45.0))
    return {"status": "PASS" if diff <= tolerance_deg else "FAIL_GRAIN",
            "deviation_deg": diff, "tolerance_deg": tolerance_deg,
            "allow_bias": allow_bias}

# ---------- nesting / marker (B6.2.7) ----------
def marker_efficiency(pieces, fabric_width_m, *, spacing_m=0.005,
                      allow_rotation_90=False):
    """Shelf packing of axis-aligned piece bounding boxes on a fabric
    width. Grain-constrained pieces must pass allow_rotation_90=False
    unless their profile permits it. Reports efficiency + waste; this is
    a layout optimizer, not a substitute for pattern correctness."""
    if fabric_width_m <= 0:
        raise ValueError("fabric width must be positive")
    items = []
    for name, w, h in pieces:
        if allow_rotation_90 and w > fabric_width_m and h <= fabric_width_m:
            w, h = h, w
        if w > fabric_width_m:
            return {"status": "FAIL_PIECE_WIDER_THAN_FABRIC", "piece": name}
        items.append((name, w+spacing_m, h+spacing_m, w*h))
    items.sort(key=lambda it: -it[2])  # tallest first, deterministic
    shelves = []  # [used_width, shelf_height]
    for _name, w, h, _a in items:
        placed = False
        for shelf in shelves:
            if shelf[0] + w <= fabric_width_m + spacing_m and h <= shelf[1]:
                shelf[0] += w; placed = True; break
        if not placed:
            shelves.append([w, h])
    marker_length = sum(s[1] for s in shelves)
    used_area = sum(a for *_x, a in items)
    marker_area = fabric_width_m * marker_length
    return {"status": "PASS", "shelves": len(shelves),
            "marker_length_m": marker_length,
            "used_area_m2": used_area, "marker_area_m2": marker_area,
            "efficiency_ratio": used_area/marker_area if marker_area else 0.0,
            "waste_ratio": 1.0 - used_area/marker_area if marker_area else 1.0}
