from __future__ import annotations

DEFAULT = {
    "name": "AnimeCharacter",
    "style": "stylized_anime",
    "unit_scale": "meters",
    "proportions": {"height": 1.7, "head_to_body_ratio": 7.0, "shoulder_width_ratio": 0.24, "hip_width_ratio": 0.16},
    "features": {"eye_size": 0.22, "eye_spacing": 0.42, "jaw_width_ratio": 0.68, "ear_size": 0.12, "nose_style": "minimal", "mouth_style": "simple"},
    "hair": {"style": "short_layered", "color": [0.08, 0.04, 0.16, 1.0], "locks": 12},
    "body": {"build": "average", "arms": True, "legs": True},
    "clothing": {"enabled": True, "top_color": [0.12, 0.2, 0.55, 1.0], "bottom_color": [0.08, 0.08, 0.12, 1.0]},
    "materials": {"skin": [0.82, 0.58, 0.48, 1.0], "eye": [0.12, 0.48, 0.85, 1.0]},
}

def default_character_spec() -> dict:
    import copy
    return copy.deepcopy(DEFAULT)

def validate_character_spec(spec: dict) -> None:
    p = spec.get("proportions", {})
    height = float(p.get("height", 0))
    ratio = float(p.get("head_to_body_ratio", 0))
    if height <= 0: raise ValueError("proportions.height deve ser > 0")
    if not 3 <= ratio <= 12: raise ValueError("head_to_body_ratio deve estar entre 3 e 12")
    for section, key in (("hair", "color"), ("clothing", "top_color"), ("materials", "skin")):
        color = spec.get(section, {}).get(key)
        if color is not None and (len(color) != 4 or any(not 0 <= float(c) <= 1 for c in color)):
            raise ValueError(f"{section}.{key} deve ser RGBA normalizado")
    if int(spec.get("hair", {}).get("locks", 0)) < 0:
        raise ValueError("hair.locks não pode ser negativo")
