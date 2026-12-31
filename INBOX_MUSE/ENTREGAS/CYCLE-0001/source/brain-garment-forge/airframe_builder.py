# SPDX-License-Identifier: MIT
"""Minimal loop-based GarmentAirframe contract for V295.

Records whether positions were scanned, referenced, or inferred.
This is not yet a full 2D image alignment / branch construction engine.
"""
from __future__ import annotations
from .extrusion_garment_builder import build_surface_from_loops

def build_airframe(body_sections, *, garment_category="torso_test", source_reference=None):
    if not isinstance(body_sections, dict) or "loops" not in body_sections:
        raise ValueError("BodySection input must contain loops")
    if source_reference is not None and not isinstance(source_reference, dict):
        raise ValueError("Reference metadata must be a dict")
    loops=body_sections["loops"]
    verts, faces=build_surface_from_loops(loops,cyclic=True)
    return {
        "schema_version":"0.1-prototype",
        "category":garment_category,
        "loops":loops,
        "topology_preflight":{"verts":len(verts),"faces":len(faces)},
        "source_scan":body_sections.get("source"),
        "scan_provenance":body_sections.get("provenance","UNKNOWN"),
        "front_reference":"NOT_PROVIDED" if source_reference is None else source_reference,
        "hidden_geometry":"INFERRED_FROM_SCAN_NOT_OBSERVED",
        "intentional_openings":body_sections.get("intentional_openings",["upper","lower"]),
        "warnings":["No sleeves or collar branches in this first prototype",
                    "Body scan v0.2 does not identify anatomical landmarks",
                    "No image-based garment contour fitted in this stage"]
    }
