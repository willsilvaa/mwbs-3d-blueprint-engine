from __future__ import annotations

def derive_dimensions(spec: dict) -> dict:
    p = spec["proportions"]; h = float(p["height"]); head = h / float(p["head_to_body_ratio"])
    return {"total_height": h, "head_height": head, "body_height": h-head, "shoulder_width": h*float(p["shoulder_width_ratio"]), "hip_width": h*float(p["hip_width_ratio"]), "head_width": head*0.78, "head_depth": head*0.72}

def ellipsoid_dimensions(width: float, height: float, depth: float, scale: float = 1.0) -> tuple[float, float, float]:
    if min(width, height, depth, scale) <= 0: raise ValueError("dimensões e escala devem ser positivas")
    return (width*scale/2, height*scale/2, depth*scale/2)
