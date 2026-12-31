from __future__ import annotations
from ..character.spec import validate_character_spec

def build_character_plan(spec: dict) -> list[dict]:
    """Return ordered, inspectable build operations; actual mesh creation is Blender-side."""
    validate_character_spec(spec)
    steps = [
        {"order": 1, "component": "body_blockout", "operation": "create_proportional_body_volumes"},
        {"order": 2, "component": "head", "operation": "create_anime_head_volume_and_jaw"},
        {"order": 3, "component": "face", "operation": "place_eyes_nose_mouth_ears"},
        {"order": 4, "component": "hair", "operation": "create_primary_hair_mass_and_locks"},
    ]
    if spec.get("body", {}).get("arms", True): steps.append({"order": len(steps)+1, "component": "arms", "operation": "create_arm_segments"})
    if spec.get("body", {}).get("legs", True): steps.append({"order": len(steps)+1, "component": "legs", "operation": "create_leg_segments"})
    if spec.get("clothing", {}).get("enabled", True): steps.append({"order": len(steps)+1, "component": "clothing", "operation": "create_clothing_shells"})
    steps.append({"order": len(steps)+1, "component": "materials", "operation": "assign_stylized_materials"})
    steps.append({"order": len(steps)+1, "component": "quality_control", "operation": "validate_dimensions_normals_and_intersections"})
    return steps
