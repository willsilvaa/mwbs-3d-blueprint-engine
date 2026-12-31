# SPDX-License-Identifier: MIT
"""V295 triangle-pair intersection counts; signed penetration requires further QA."""
from __future__ import annotations

def intersecting_triangle_pairs(garment, body):
    from mathutils.bvhtree import BVHTree
    def tree(obj):
        m=obj.data
        return BVHTree.FromPolygons([tuple(obj.matrix_world@v.co) for v in m.vertices],
                                    [tuple(p.vertices) for p in m.polygons],all_triangles=False)
    return len(tree(garment).overlap(tree(body)))
