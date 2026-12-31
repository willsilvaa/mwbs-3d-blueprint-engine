# SPDX-License-Identifier: MIT
"""Garment Forge V295: deterministic continuous surface from ordered contour loops.

Implementation of ALGORITMO_EXTRUSAO_PROCEDURAL.md sections 9, 11 and 15.
This is the topology engine, not an image interpreter or a complete garment
generator. Source loops must already be aligned, measured and collision-checked.
No use of extrude_vert_indiv; every adjacent loop is joined by quad faces.
"""
from __future__ import annotations
import math

VERSION = "0.1.0-prototype"

def _point3(p):
    if len(p) != 3:
        raise ValueError("Each point must contain xyz")
    point = tuple(float(v) for v in p)
    if not all(math.isfinite(v) for v in point):
        raise ValueError("Non-finite coordinates")
    return point

def build_surface_from_loops(loops, *, cyclic=True):
    """Create an ordered quad surface from shape-compatible guide loops.

    loops: 2+ sections, each 3+ (cyclic) or 2+ (open) ordered xyz points.
    Returns (vertices, faces). Each face connects two adjacent loops.
    For a cyclic ring mesh, first and last rings remain OPEN (intended
    neckline/hem) until a specified boundary implementation closes them.
    """
    if len(loops) < 2:
        raise ValueError("At least two section loops are required")
    width = len(loops[0])
    if width < (3 if cyclic else 2):
        raise ValueError("Insufficient vertices per contour")
    clean = []
    for index, loop in enumerate(loops):
        if len(loop) != width:
            raise ValueError("Section %d has %d points, expected %d" % (index, len(loop), width))
        points = [_point3(p) for p in loop]
        for i in range(width - 1):
            if sum((points[i][j] - points[i+1][j])**2 for j in range(3)) < 1e-14:
                raise ValueError("Repeated consecutive points in ring %d" % index)
        if cyclic and sum((points[-1][j]-points[0][j])**2 for j in range(3)) < 1e-14:
            raise ValueError("Repeated seam vertex in ring %d" % index)
        clean.append(points)
    vertices = [p for loop in clean for p in loop]
    faces = []
    step_count = width if cyclic else width - 1
    for row in range(len(clean) - 1):
        for i in range(step_count):
            nxt = (i + 1) % width
            a = row * width + i
            b = row * width + nxt
            c = (row + 1) * width + nxt
            d = (row + 1) * width + i
            faces.append((a, b, c, d))
    return vertices, faces

def build_bmesh_from_loops(loops, *, cyclic=True):
    """Use BMesh to construct ONE connected mesh, validate quad degeneracy."""
    import bmesh
    verts, faces = build_surface_from_loops(loops, cyclic=cyclic)
    bm = bmesh.new()
    try:
        refs = [bm.verts.new(v) for v in verts]
        bm.verts.ensure_lookup_table()
        for f in faces:
            bm.faces.new(tuple(refs[i] for i in f))
        bm.faces.ensure_lookup_table()
        for f in bm.faces:
            if f.calc_area() <= 1e-10:
                raise ValueError("Degenerate face detected")
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
        return bm
    except Exception:
        bm.free()
        raise

def create_continuous_garment(name, loops, collection, *, cyclic=True):
    """Create a single staged Blender mesh and preserve all source objects."""
    import bpy
    if name in bpy.data.objects:
        raise ValueError("Output name already exists; originals are protected")
    bm = build_bmesh_from_loops(loops, cyclic=cyclic)
    try:
        mesh = bpy.data.meshes.new(name + "_MESH")
        bm.to_mesh(mesh)
        mesh.update()
    finally:
        bm.free()
    obj = bpy.data.objects.new(name, mesh)
    collection.objects.link(obj)
    obj["garment_forge_extrusion_version"] = VERSION
    obj["garment_forge_source"] = "ordered_loop_airframe"
    obj["garment_forge_state"] = "PROTOTYPE_NOT_RIGGED_NOT_IMAGE_MATCHED"
    return obj
