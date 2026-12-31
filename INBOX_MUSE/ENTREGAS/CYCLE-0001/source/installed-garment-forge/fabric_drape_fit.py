# SPDX-License-Identifier: MIT
"""V297: fabric-first T-pose fitting and a Blender Cloth staging setup.

Correct separation of responsibilities:
1) Build a single continuous shirt without sculpted breast geometry.
2) Flatten front chest to a horizontally supported fabric envelope.
3) Allow the cloth COLLISION SIMULATION to reproduce physical drape.
4) Fit non-chest zones close to the body before simulation.
Requires the T-pose GF wireframe mesh, Z-up and coordinates in metres.
Not an automatic clothing design AI. Caller MUST validate BVH/poses/bake.
"""
from __future__ import annotations
import math

VERSION="0.1.0-v297-test"

def _smooth(value):
    t=max(0.0,min(1.0,float(value)))
    return t*t*(3-2*t)

def flatten_chest_envelope(mesh_obj, scan_obj, *,
                           front_y=-0.45,
                           x_width=0.11,
                           initial_gap_m=0.008,
                           rows=28):
    """Build a continuous shallow fabric envelope over the bust, NOT breasts.

    Intentionally leaves more clearance in the centre between contact peaks.
    Mesh is changed in place: run ONLY on a separate staging copy.
    Assumes scan and garment mesh local coordinates match scene world.
    """
    from mathutils import Vector
    from mathutils.bvhtree import BVHTree
    assert mesh_obj.type=="MESH" and scan_obj.type=="MESH"
    skin=scan_obj.data
    bvh=BVHTree.FromPolygons([tuple(v.co) for v in skin.vertices],
                             [tuple(p.vertices) for p in skin.polygons],
                             all_triangles=False)
    envelope={}
    for j in range(rows):
        z=1.13+j*0.008
        yy=[]
        for i in range(29):
            x=-x_width+(2*x_width*i/28)
            hit,normal,face,dist=bvh.ray_cast(Vector((x,front_y,z)),
                                              Vector((0,1,0)),.55)
            if hit is not None:yy.append(hit.y)
        if len(yy)<20:raise ValueError("Incomplete front torso scan section")
        envelope[round(z,4)]=min(yy)
    moved=0
    for vert in mesh_obj.data.vertices:
        p=vert.co;z=p.z
        if z<1.13 or z>1.33 or p.y>-.03 or abs(p.x)>.16:continue
        closest=min(envelope,key=lambda zz:abs(zz-z))
        supported_y=envelope[closest]-initial_gap_m + .004*(
            min(1,abs(p.x)/.11)**2)
        wz=_smooth((z-1.13)/.06)*(1-_smooth((z-1.275)/.055))
        wx=1-_smooth((abs(p.x)-.105)/.055)
        displacement=(supported_y-p.y)*wz*wx
        if abs(displacement)>1e-7:
            p.y+=displacement;moved+=1
    mesh_obj.data.update()
    mesh_obj["gf_drape_flattener"]=VERSION
    return {"moved":moved,"initial_gap_m":initial_gap_m,
            "source":scan_obj.name,"provenance":"T_SCAN_SURFACE_ENVELOPE"}

def close_fit_non_chest(mesh_obj, scan_obj, *,
                        target_gap_m=.009):
    """Narrow loose non-chest fit but preserve an unsupported chest bridge.

    Does not guarantee triangle-level nonpenetration. Validate with BVHTree.
    """
    from mathutils.bvhtree import BVHTree
    skin=scan_obj.data
    tree=BVHTree.FromPolygons([tuple(v.co) for v in skin.vertices],
                              [tuple(f.vertices) for f in skin.polygons],
                              all_triangles=False)
    count=0
    for vertex in mesh_obj.data.vertices:
        p=vertex.co
        if p.z>1.345 or abs(p.x)>.21:continue
        hit,n,i,d=tree.find_nearest(p)
        if hit is None or n.dot(p-hit)<.003:continue
        chest=(_smooth((p.z-1.12)/.055)
               *(1-_smooth((p.z-1.283)/.058))
               *(1 if p.y<-.04 else 0))
        strength=.8*(1-chest)
        strength*=1-_smooth((p.z-1.31)/.05)
        strength*=1-_smooth((abs(p.x)-.155)/.055)
        if strength<.001:continue
        offset=(hit+n*target_gap_m-p)*strength
        if offset.length>.038:offset*=.038/offset.length
        p+=offset;count+=1
    mesh_obj.data.update()
    mesh_obj["gf_drape_closefit"]=VERSION
    return {"moved":count,"target_gap_m":target_gap_m,
            "source":scan_obj.name}

def configure_cloth_test(cloth_obj, body_collider, collider_collection,
                         *, start=1,end=35):
    """Set up ONE staging cloth. The collider must ALREADY have Collision.

    Caller must create a protected independent staging garment first; collider
    mesh must be independent from the canonical skinned character object.
    """
    import bpy
    if any(m.type=="CLOTH" for m in cloth_obj.modifiers):
        raise RuntimeError("Cloth already exists: do not overwrite cache")
    group=cloth_obj.vertex_groups.get("GF_NECK_SHOULDER_PIN")
    if group is None:group=cloth_obj.vertex_groups.new(name="GF_NECK_SHOULDER_PIN")
    for v in cloth_obj.data.vertices:
        x,y,z=v.co
        top=min(1,max(0,(z-1.375)/.045))
        shoulder=min(1,max(0,(z-1.355)/.035))*min(1,max(0,(abs(x)-.08)/.045))
        weight=max(top,shoulder*.8)
        if weight>.0005:group.add([v.index],weight,"REPLACE")
    if not any(m.type=="COLLISION" for m in body_collider.modifiers):
        raise RuntimeError("Collision proxy has no Collision modifier")
    old=bpy.context.view_layer.objects.active
    for o in bpy.context.selected_objects:o.select_set(False)
    cloth_obj.select_set(True);bpy.context.view_layer.objects.active=cloth_obj
    try:
        bpy.ops.object.modifier_add(type="CLOTH")
    finally:
        bpy.context.view_layer.objects.active=old
    m=next(m for m in cloth_obj.modifiers if m.type=="CLOTH")
    m.settings.quality=6;m.settings.mass=.18
    m.settings.vertex_group_mass=group.name
    m.settings.tension_stiffness=12
    m.settings.compression_stiffness=12
    m.settings.shear_stiffness=5
    m.settings.bending_stiffness=.45
    m.settings.air_damping=1.2
    m.collision_settings.use_collision=True
    m.collision_settings.distance_min=.004
    m.collision_settings.collision_quality=4
    m.collision_settings.collection=collider_collection
    m.collision_settings.use_self_collision=False
    m.point_cache.frame_start=start;m.point_cache.frame_end=end
    cloth_obj["gf_drape_physics"]=VERSION
    return {"modifier":m.name,"start":start,"end":end,
            "physics_contact_gap_m":.004,"source":"T_POSE_GRAVITY_STAGING",
            "requires_cache_bake":True}
