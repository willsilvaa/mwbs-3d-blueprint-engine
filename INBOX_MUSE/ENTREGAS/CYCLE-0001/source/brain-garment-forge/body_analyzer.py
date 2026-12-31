# SPDX-License-Identifier: MIT
"""V295 lightweight body-scan adapter; uses explicit T pose and known Z-up.

The Garment Forge scanner v0.2 does NOT provide real anatomical landmarks.
This adapter samples inferred torso sections from its evaluated mesh and marks
all coordinates as "SCAN_RAY_INFERRED". Not an automatic clothing pattern.
"""
from __future__ import annotations
import math

def sample_torso_loops(scan_object, heights, *, samples=40, center_xy=(0.0,-0.015), ease_m=0.018, max_ray_m=0.55):
    from mathutils import Vector
    from mathutils.bvhtree import BVHTree
    if scan_object.type!="MESH" or samples<12 or len(heights)<2:
        raise ValueError("Need scanner mesh, 12+ samples and at least two sections")
    mesh=scan_object.data
    coords=[tuple(scan_object.matrix_world@v.co) for v in mesh.vertices]
    triangles=[tuple(f.vertices) for f in mesh.polygons]
    bvh=BVHTree.FromPolygons(coords,triangles,all_triangles=False)
    loops=[]
    for z in heights:
        section=[]
        for i in range(samples):
            angle=2*math.pi*i/samples
            ray=Vector((math.cos(angle),math.sin(angle),0))
            origin=Vector((center_xy[0],center_xy[1],float(z)))
            hit,normal,face,d=bvh.ray_cast(origin,ray,max_ray_m)
            if hit is None:
                raise ValueError("Missing body cross section at z=%.4f sample=%d" % (z,i))
            section.append(tuple(hit+ray*ease_m))
        loops.append(section)
    return {"loops":loops,"source":scan_object.name,"provenance":"SCAN_RAY_INFERRED",
            "front_reference":"NOT_PROVIDED","units":"meters","offset_m":ease_m,
            "intentional_openings":["upper_torso","hem"]}
