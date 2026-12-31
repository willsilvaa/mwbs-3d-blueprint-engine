# SPDX-License-Identifier: MIT
"""V298 Garment Forge: animated cloth + four connected stitched-edge flanges.

This is a staged helper module; the equivalent operations were validated live
in Mixar 3D / Blender 5.2. This file has not been imported end-to-end via the
Mixar script sandbox. Keep source, animation and existing cloth caches intact.
"""

VERSION = "0.1-v298-test"

def add_continuous_trims(mesh_obj):
    """Extrude open neck, hem and cuff boundary loops in SAME mesh (not parts).

    Assumes GF V296/V297 1.69m T-pose shirt coordinates (metres, Z-up).
    Caller MUST clone the object before calling. Do not mutate a baked Cloth
    mesh; make an independent stage and bake a NEW cache afterward.
    """
    import bmesh
    from mathutils import Vector
    if mesh_obj.type != 'MESH' or len(mesh_obj.data.vertices) != 1952:
        raise ValueError("Expected source V296 topology 1952 vertices")
    bm=bmesh.new()
    try:
        bm.from_mesh(mesh_obj.data)
        bm.verts.ensure_lookup_table()
        edges={e for e in bm.edges if e.is_boundary}
        connected=[]
        while edges:
            seed=edges.pop();group={seed};stack=[seed]
            while stack:
                ed=stack.pop()
                for v in ed.verts:
                    for next_edge in v.link_edges:
                        if next_edge in edges:
                            edges.remove(next_edge)
                            group.add(next_edge)
                            stack.append(next_edge)
            connected.append(group)
        if sorted(len(g) for g in connected)!=[30,30,64,64]:
            raise ValueError("Unexpected garment border loops")
        counts={}
        for group in connected:
            original=set(v for e in group for v in e.verts)
            mean_x=sum(v.co.x for v in original)/len(original)
            mean_z=sum(v.co.z for v in original)/len(original)
            kind=('HEM' if mean_z < 1.08 else 'CUFF_R' if mean_x>.25
                  else 'CUFF_L' if mean_x<-.25 else 'COLLAR')
            counts[kind]=len(group)
            cloned={}
            for old in original:
                p=old.co.copy()
                if kind=='HEM':
                    p=Vector((p.x*1.01,-.015+(p.y+.015)*1.01,p.z-.010))
                elif kind=='COLLAR':
                    p=Vector((p.x*1.025,-.015+(p.y+.015)*1.025,p.z+.008))
                else:
                    side=1 if kind=='CUFF_R' else -1
                    p=Vector((p.x+side*.010,-.017+(p.y+.017)*.955,
                              1.335+(p.z-1.335)*.955))
                cloned[old]=bm.verts.new(p)
            for e in group:
                a,b=e.verts
                source=e.link_faces[0]
                forward=any(l.vert==a and l.link_loop_next.vert==b
                            for l in source.loops)
                bm.faces.new((b,a,cloned[a],cloned[b]) if forward
                             else (a,b,cloned[b],cloned[a]))
        bm.faces.ensure_lookup_table()
        if sum(f.calc_area()<=1e-10 for f in bm.faces):
            raise ValueError('Degenerate trim face')
        bm.to_mesh(mesh_obj.data)
        mesh_obj.data.update()
        mesh_obj['GF_v298']='Staged connected hems and neckline and sleeve cuffs'
        return {'verts':len(mesh_obj.data.vertices),
                'faces':len(mesh_obj.data.polygons),'regions':counts}
    finally:
        bm.free()


def configure_animated_cloth(obj, test_rig, collider_collection):
    """Configure Cloth on rigged garment only, without rebaking other objects.

    Assumes weights have been transferred to an INDEPENDENT rig copy and
    inverse LBS bind was validated in its initial pose. The caller must verify
    a Collision modifier exists after Armature on the cloned collider.
    """
    import bpy
    if any(m.type=='CLOTH' for m in obj.modifiers):
        raise ValueError('Cloth exists; protect existing cache')
    if not obj.modifiers or obj.modifiers[0].type!='ARMATURE':
        raise ValueError('Place Armature modifier before Cloth')
    if obj.modifiers[0].object!=test_rig:
        raise ValueError('Garment rig must be independent animation test rig')
    pin=obj.vertex_groups.get('V298_DYNAMIC_SUPPORT_NECK_SHOULDER_CUFF')
    if pin is None:
        pin=obj.vertex_groups.new(name='V298_DYNAMIC_SUPPORT_NECK_SHOULDER_CUFF')
        for v in obj.data.vertices:
            p=v.co
            top=min(1,max(0,(p.z-1.37)/.057))
            shoulder=min(1,max(0,(p.z-1.342)/.047))*min(
                1,max(0,(abs(p.x)-.075)/.05))
            cuff=min(1,max(0,(abs(p.x)-.270)/.065))*.9
            weight=max(top,shoulder*.76,cuff)
            if weight>.0005:pin.add([v.index],weight,'REPLACE')
    old=bpy.context.view_layer.objects.active
    for selected in bpy.context.selected_objects:selected.select_set(False)
    obj.select_set(True);bpy.context.view_layer.objects.active=obj
    try:bpy.ops.object.modifier_add(type='CLOTH')
    finally:bpy.context.view_layer.objects.active=old
    cloth=next(m for m in obj.modifiers if m.type=='CLOTH')
    cloth.settings.vertex_group_mass=pin.name
    cloth.settings.quality=7;cloth.settings.mass=.18
    cloth.settings.tension_stiffness=12
    cloth.settings.compression_stiffness=12
    cloth.settings.shear_stiffness=5
    cloth.settings.bending_stiffness=.45
    cloth.settings.air_damping=1.2
    cloth.collision_settings.use_collision=True
    cloth.collision_settings.collection=collider_collection
    cloth.collision_settings.distance_min=.004
    cloth.collision_settings.collision_quality=5
    cloth.collision_settings.use_self_collision=False
    cloth.point_cache.frame_start=1;cloth.point_cache.frame_end=35
    return {'modifier':cloth.name,'frames':(1,35),
            'requires_bake':True,'self_collision':False,
            'clearance_m':.004}
