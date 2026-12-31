"""Adaptador não destrutivo MB-Lab -> Blueprint Anatomy Engine.

Auditável em Blender/Mixar. Não instancia, finaliza, remalha, aplica ou
exporta personagens. Topologia é medida na malha original, sem to_mesh().
"""
from __future__ import annotations
import hashlib
import json
import math

MBLAB_IDS = ("MBLab", "mb_lab", "manuelbastionilab")
IDENTIFIER_KEYS = ("manuellab_id", "manuellab_vers", "mblab_character", "mblab_character_name")


def addon_active(bpy):
    names = list(bpy.context.preferences.addons.keys())
    return any(name in names for name in MBLAB_IDS)


def _safe_float(value):
    out = float(value)
    if not math.isfinite(out):
        raise ValueError("Coordenadas da malha precisam ser finitas")
    return out


def inspect_session(bpy, scene=None):
    scene = scene or bpy.context.scene
    enabled = addon_active(bpy)
    props = {}
    for key in ("mblab_template_name", "mblab_character_name",
                "mblab_body_mass", "mblab_body_tone", "mblab_use_ik", "mblab_use_muscle"):
        if hasattr(scene, key):
            val = getattr(scene, key)
            props[key] = _safe_float(val) if isinstance(val, float) else val
    return {
        "source": "MBLab",
        "addon_active": enabled,
        "template": str(props.get("mblab_template_name", "")),
        "parameters_read_only": props,
        "controls_verified": enabled and "mblab_body_mass" in props and "mblab_body_tone" in props,
        "apply_enabled": False,
        "production_gate": "HOLD"
    }


def inspect_mesh(bpy, obj, *, landmarks=None, scene=None):
    """Captura contagens, fingerprint topológica e escala real (unidade m).
    
    landmarks: mapa explícito {nome: índice_de_vértice}. Nunca adivinha
    landmarks com base em bbox ou posições de tela.
    """
    if obj is None or obj.type != "MESH":
        raise ValueError("Selecione uma malha MB-Lab para auditoria")
    scene = scene or bpy.context.scene
    mesh = obj.data
    if not mesh.vertices or not mesh.polygons:
        raise ValueError("A malha selecionada não tem geometria")
    scale = _safe_float(scene.unit_settings.scale_length)
    if scale <= 0:
        raise ValueError("Escala de cena inválida")
    h = hashlib.sha256()
    h.update(("vertices:%d|edges:%d|faces:%d|" %
              (len(mesh.vertices), len(mesh.edges), len(mesh.polygons))).encode("ascii"))
    for edge in mesh.edges:
        h.update(("%d:%d;" % tuple(sorted(edge.vertices))).encode("ascii"))
    for polygon in mesh.polygons:
        h.update(("%d;" % len(polygon.vertices)).encode("ascii"))
        for index in polygon.vertices:
            h.update(("%d," % index).encode("ascii"))
    mins = [float("inf")] * 3
    maxs = [float("-inf")] * 3
    for vertex in mesh.vertices:
        world = obj.matrix_world @ vertex.co
        for axis in range(3):
            measure = _safe_float(world[axis]) * scale
            mins[axis] = min(mins[axis], measure)
            maxs[axis] = max(maxs[axis], measure)
    mapped = {}
    for name, index in (landmarks or {}).items():
        if not isinstance(name, str) or not isinstance(index, int) or isinstance(index, bool):
            raise ValueError("Landmarks exigem nome e índice inteiro")
        if index < 0 or index >= len(mesh.vertices):
            raise ValueError("Landmark fora da malha: " + name)
        point = obj.matrix_world @ mesh.vertices[index].co
        mapped[name] = [round(_safe_float(c) * scale, 8) for c in point]
    provenance = {}
    for key in IDENTIFIER_KEYS:
        if key in obj:
            provenance[key] = str(obj[key])[:120]
    return {
        "source": "MBLab",
        "object": obj.name,
        "provenance_metadata": provenance,
        "source_confirmed": bool(provenance),
        "vertex_count": len(mesh.vertices),
        "edge_count": len(mesh.edges),
        "face_count": len(mesh.polygons),
        "topology_sha256": h.hexdigest(),
        "bounds_m": {"min": [round(n, 8) for n in mins],
                     "max": [round(n, 8) for n in maxs],
                     "size": [round(b-a, 8) for a, b in zip(mins, maxs)]},
        "landmarks_m": mapped,
        "landmarks_explicit": bool(mapped),
        "geometry_qa": "INSPECTED_ONLY",
        "deformation_qa": "NOT_TESTED",
        "production_gate": "HOLD"
    }


def landmark_distances_m(snapshot, pairs):
    landmarks = snapshot.get("landmarks_m", {})
    result = {}
    for metric, endpoints in pairs.items():
        if not isinstance(endpoints, (list, tuple)) or len(endpoints) != 2:
            raise ValueError("Cada medida precisa de dois landmarks")
        left, right = endpoints
        if left not in landmarks or right not in landmarks:
            raise ValueError("Landmark não registrado para " + metric)
        result[metric] = math.dist(landmarks[left], landmarks[right])
    return result


def audit_scene(bpy, context=None):
    """Operação segura do painel. Nunca escreve na cena."""
    context = context or bpy.context
    info = inspect_session(bpy, context.scene)
    obj = context.active_object
    if not info["addon_active"]:
        return {"status": "HOLD_MBLAB_DISABLED", "session": info, "mesh": None}
    if obj is None or obj.type != "MESH":
        return {"status": "HOLD_SELECT_MBLAB_MESH", "session": info, "mesh": None}
    snap = inspect_mesh(bpy, obj, scene=context.scene)
    return {
        "status": "AUDIT_READ_ONLY" if snap["source_confirmed"] else "HOLD_UNVERIFIED_MBLAB_PROVENANCE",
        "session": info,
        "mesh": snap,
        "next": "Fazer correspondência de landmarks com referências front/side/back e escala",
        "production_gate": "HOLD"
    }
