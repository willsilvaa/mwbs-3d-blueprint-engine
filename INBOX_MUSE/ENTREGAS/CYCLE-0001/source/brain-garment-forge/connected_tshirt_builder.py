# SPDX-License-Identifier: MIT
"""V296 prototype: ONE continuous T-shirt mesh by loop growth and sleeve branching.

Extends ALGORITMO_EXTRUSAO_PROCEDURAL.md sections 9-11.  Works with an
already-evaluated Garment Forge T-pose body scan.  It does not interpret 2D
reference images and is NOT the complete 1.0 algorithm.
"""
from __future__ import annotations
import math

VERSION = "0.2.0-branch-prototype"

def build_connected_tshirt(
    scan_object, target_collection, *,
    name="GF_CONNECTED_TSHIRT_STAGING",
    segments=64, torso_rows=29,
    lower_z=0.99, upper_z=1.43,
    base_clearance_m=0.028,
    upper_limit=1.285,
    left_right_hole_rows=(18,25),
    center_xy=(0.0,-0.015),
    neck_target_z=1.435,
    sleeve_ring_profiles=((.222,.080,.073),(.275,.078,.072),(.335,.068,.068)),
    correct_near_body=True
):
    """Single object: quad torso with side face-patch openings, extruded sleeves.

    Body scanner must be in the same coordinate frame, Z-up, metres, T-pose.
    Image reference: NOT PROVIDED.  Sleeve cutouts are mirrored in the mesh.
    Hole widths require a 64-point torso with opening indices centered at
    theta=0 and theta=pi; generic adaptive patterning is not supported yet.
    """
    import bpy
    import bmesh
    from mathutils import Vector
    from mathutils.bvhtree import BVHTree
    if scan_object.type != "MESH":
        raise TypeError("Expected evaluated Garment Forge T-pose scan mesh")
    if segments != 64 or torso_rows != 29:
        raise ValueError("V296 prototype supports 64x29 torso grid only")
    if name in bpy.data.objects:
        raise ValueError("Staged output already exists: " + name)
    if base_clearance_m <= 0:
        raise ValueError("Clearance must be positive")
    transform = scan_object.matrix_world
    skincoords = [tuple(transform @ v.co) for v in scan_object.data.vertices]
    skinfaces = [tuple(p.vertices) for p in scan_object.data.polygons]
    body_tree = BVHTree.FromPolygons(skincoords,skinfaces,all_triangles=False)

    def ray_dist(z, angle):
        d=Vector((math.cos(angle),math.sin(angle),0))
        origin=Vector((center_xy[0],center_xy[1],z))
        hit,normal,index,dist=body_tree.ray_cast(origin,d,.65)
        return dist if hit is not None else None

    def fitted_radius(z,angle):
        if z <= upper_limit:
            value=ray_dist(z,angle)
            if value is None:value=ray_dist(1.27,angle)
        else:
            lower=ray_dist(1.275,angle)
            upper=ray_dist(neck_target_z,angle)
            if lower is None or upper is None:
                raise ValueError("T scan has missing torso/neck section at %.4f" % z)
            alpha=max(0,min(1,(z-upper_limit)/.145))
            alpha=alpha*alpha*(3-2*alpha)
            value=lower*(1-alpha)+upper*alpha
        if value is None:raise ValueError("Missing contour at %.4f" % z)
        return max(.055, value+base_clearance_m)

    verts=[]
    for row in range(torso_rows):
        z=lower_z+(upper_z-lower_z)*row/(torso_rows-1)
        for col in range(segments):
            theta=2*math.pi*col/segments-math.pi/2
            radius=fitted_radius(z,theta)
            verts.append((radius*math.cos(theta)+center_xy[0],
                          radius*math.sin(theta)+center_xy[1],z))
    faces=[]
    hole_row_start,hole_row_end=left_right_hole_rows
    holes=[(1,12,20),(-1,44,52)]
    for row in range(torso_rows-1):
        for col in range(segments):
            if hole_row_start<=row<hole_row_end and any(
                    start<=col<end for side,start,end in holes):
                continue
            nxt=(col+1)%segments
            faces.append((row*segments+col,row*segments+nxt,
                          (row+1)*segments+nxt,(row+1)*segments+col))
    for side,left,right in holes:
        border=[]
        for col in range(left,right+1):border.append(hole_row_start*segments+col)
        for row in range(hole_row_start+1,hole_row_end+1):border.append(row*segments+right)
        for col in range(right-1,left-1,-1):border.append(hole_row_end*segments+col)
        for row in range(hole_row_end-1,hole_row_start,-1):border.append(row*segments+left)
        prior=border
        cy=center_xy[1]-.002;cz=1.335
        my=max(.008,max(abs(verts[j][1]-cy) for j in border))
        mz=max(.008,max(abs(verts[j][2]-cz) for j in border))
        for center_x,radius_y,radius_z in sleeve_ring_profiles:
            ring=[]
            for index in border:
                pos=verts[index]
                yy=(pos[1]-cy)/my
                zz=(pos[2]-cz)/mz
                den=max(.0001,math.hypot(yy,zz))
                ring.append(len(verts))
                verts.append((center_xy[0]+side*center_x,
                              cy+radius_y*yy/den,cz+radius_z*zz/den))
            for j in range(len(prior)):
                next_j=(j+1)%len(prior)
                faces.append((prior[j],prior[next_j],ring[next_j],ring[j]))
            prior=ring
    mesh=bpy.data.meshes.new(name+"_DATA")
    mesh.from_pydata(verts,[],faces)
    mesh.update()
    bm=bmesh.new()
    try:
        bm.from_mesh(mesh)
        bm.verts.ensure_lookup_table()
        unused=[v for v in bm.verts if not v.link_edges]
        if unused:bmesh.ops.delete(bm,geom=unused,context="VERTS")
        bm.to_mesh(mesh)
    finally:
        bm.free()
    if correct_near_body:
        # Signed orientation is approximated from the local surface normal.
        # Still require BVH triangle intersection QA, including extra poses.
        for v in mesh.vertices:
            if v.co.z<1.24:continue
            near,normal,face,dist=body_tree.find_nearest(v.co)
            if near is None:continue
            if normal.dot(v.co-near)<.018:
                target=near+normal*.020
                if (target-v.co).length<.065:
                    v.co=target
        mesh.update()
    garment=bpy.data.objects.new(name,mesh)
    target_collection.objects.link(garment)
    garment["gf_version"]=VERSION
    garment["gf_provenance"]="SCAN_INFERRED_NO_2D_REFERENCE"
    garment["gf_open_boundaries"]="neck,hem,left_cuff,right_cuff"
    garment["gf_qa"]="not passed until mesh and BVH tests on this specific run"
    return garment
