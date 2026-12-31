# SPDX-License-Identifier: MIT
"""Garment Forge V295 topology QA for one Blender mesh output."""
from __future__ import annotations

def inspect_mesh(mesh_obj, *, area_epsilon=1e-10):
    import bmesh
    if mesh_obj.type != "MESH":
        raise TypeError("Expected Blender mesh object")
    bm=bmesh.new()
    try:
        bm.from_mesh(mesh_obj.data)
        bm.verts.ensure_lookup_table()
        bm.faces.ensure_lookup_table()
        bm.edges.ensure_lookup_table()
        pending=set(bm.verts)
        components=[]
        while pending:
            root=pending.pop()
            linked={root}
            todo=[root]
            while todo:
                current=todo.pop()
                for edge in current.link_edges:
                    neighbor=edge.other_vert(current)
                    if neighbor in pending:
                        pending.remove(neighbor)
                        todo.append(neighbor)
                        linked.add(neighbor)
            components.append(len(linked))
        degenerate=sum(1 for face in bm.faces if face.calc_area()<=area_epsilon)
        open_edges=sum(1 for edge in bm.edges if edge.is_boundary)
        non_manifold=sum(1 for edge in bm.edges if not edge.is_manifold)
        loose=sum(1 for vertex in bm.verts if not vertex.link_edges)
        return {
            "vertices":len(bm.verts),"faces":len(bm.faces),
            "connected_components":len(components),
            "component_vertex_counts":sorted(components,reverse=True),
            "degenerate_faces":degenerate,
            "boundary_edges":open_edges,
            "non_manifold_edges_including_intended_openings":non_manifold,
            "loose_vertices":loose,
            "is_continuous":len(components)==1 and loose==0
        }
    finally:
        bm.free()
