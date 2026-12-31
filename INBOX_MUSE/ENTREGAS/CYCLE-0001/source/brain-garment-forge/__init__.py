"""Garment Forge procedural extrusion extension — V295 experimental package.

Use with Blender 5.2+ Python API. Do not install this directory as a
replacement for the existing blender_addon/garment_forge package.
"""
from .connected_tshirt_builder import build_connected_tshirt
from .extrusion_garment_builder import (
    VERSION, build_surface_from_loops,
    build_bmesh_from_loops, create_continuous_garment,
)
