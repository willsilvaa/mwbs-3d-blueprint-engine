# SPDX-License-Identifier: MIT
"""Garment Forge V317: continuous topology reconstructed by extruding selected
quad faces from a scanned support-wireframe.

Input: V316 chair curves (leg centerlines, back supports, arm supports), foot
bounding boxes and seat limits. Output: ONE watertight, connected quad-dominant
mesh for the structural chair frame, 4 legs and four integrated rubber feet.
No detached feet, no separate leg curve needed. Non-destructive to originals.
"""
import bpy
import bmesh
import math
from collections import deque

X_GRID=(-.265,-.222,-.180,-.100,.100,.180,.222,.265)
Y_GRID=(-.245,-.208,-.164,-.100,-.060,-.020,.020,.060,.100,.164,.208,.245)
BOTTOM_Z=.405
TOP_Z=.450

def _source_points(root, suffix):
    source=bpy.data.objects[root.name+"__"+suffix]
    assert source.type=="CURVE" and len(source.data.splines)==1
    points=[tuple(float(p.co[i]) for i in range(3)) for p in source.data.splines[0].points]
    assert len(points)>=2, suffix
    return points

def scan_original_wireframe(root):
    """Measurable geometrical centerlines, not a guessed 3D video reconstruction."""
    legs={}
    backs={}
    arms={}
    for side in ("L","R"):
        for placement in ("FRONT","REAR"):
            name=placement+"_LEG_"+side
            foot=bpy.data.objects[root.name+"__"+placement+"_FOOT_"+side]
            legs[(placement,side)]=dict(curve=_source_points(root,name),
                foot_center=tuple(float(v) for v in foot.location),
                foot_size=tuple(float(v) for v in foot.dimensions))
        backs[side]=_source_points(root,"BACKREST_SUPPORT_"+side)
        arms[side]=_source_points(root,"ARM_BRACKET_"+side)
    return dict(legs=legs,backs=backs,arms=arms,source_root=root.name)

def _materials():
    m=bpy.data.materials["V316_PBR_TITANIUM_CHAIR_FRAME"]
    r=bpy.data.materials["V316_PBR_RUBBER_FEET"]
    return m,r

def create_connected_frame(root,coll,wire, mesh_name=None):
    """Mesh is one topological component; extrusion grows 8 branches off a seat hub.

    The quad grid is the shared wireframe. Remove one quad per desired branch,
    then generate loops directly from its four vertices; no object placements
    or independent cubes at leg or foot ends. Material transitions happen within
    the same mesh by face index.
    """
    xs,ys=X_GRID,Y_GRID
    nx,ny=len(xs),len(ys)
    verts=[]
    def v(x,y,z):
        verts.append((float(x),float(y),float(z)))
        return len(verts)-1
    bottom=[[v(x,y,BOTTOM_Z) for y in ys] for x in xs]
    top=[[v(x,y,TOP_Z) for y in ys] for x in xs]
    faces=[]; materials=[]; labels=[]
    def face(indices,material=0,part=0):
        faces.append(tuple(indices));materials.append(material);labels.append(part)
    foot_cells={(1,1):( "FRONT","L"),(5,1):("FRONT","R"),
                (1,9):("REAR","L"),(5,9):("REAR","R")}
    back_cells={(1,9):"L",(5,9):"R"}
    arm_cells={(1,4):"L",(5,4):"R"}
    def cell(grid,i,j,flip=False):
        ids=(grid[i][j],grid[i+1][j],grid[i+1][j+1],grid[i][j+1])
        return tuple(reversed(ids)) if flip else ids
    for i in range(nx-1):
        for j in range(ny-1):
            if (i,j) not in foot_cells:
                face(cell(bottom,i,j,True),0,0)
            if (i,j) not in back_cells and (i,j) not in arm_cells:
                face(cell(top,i,j),0,0)
    # Outer hub sides. Seat structure is continuous and capped with quad grid.
    for i in range(nx-1):
        face((bottom[i][0],bottom[i+1][0],top[i+1][0],top[i][0]),0,0)
        face((bottom[i+1][-1],bottom[i][-1],top[i][-1],top[i+1][-1]),0,0)
    for j in range(ny-1):
        face((bottom[0][j+1],bottom[0][j],top[0][j],top[0][j+1]),0,0)
        face((bottom[-1][j],bottom[-1][j+1],top[-1][j+1],top[-1][j]),0,0)

    def extrude_quad(start,sections,part_id,material_at_step):
        """Each ring is four vertices whose order comes from a scan-driven face."""
        previous=list(start)
        x0=sum(verts[k][0] for k in previous)/4
        y0=sum(verts[k][1] for k in previous)/4
        dx=max(abs(verts[k][0]-x0) for k in previous)
        dy=max(abs(verts[k][1]-y0) for k in previous)
        signs=[((verts[k][0]-x0)/dx,(verts[k][1]-y0)/dy) for k in previous]
        for si,(cx,cy,z,width,depth) in enumerate(sections):
            ring=[v(cx+sx*width*.5,cy+sy*depth*.5,z) for sx,sy in signs]
            tag=material_at_step(si,z)
            for k in range(4):
                face((previous[k],previous[(k+1)%4],ring[(k+1)%4],ring[k]),tag,part_id)
            previous=ring
        face(previous,material_at_step(len(sections),sections[-1][2]),part_id)

    for (i,j),(place,side) in foot_cells.items():
        item=wire["legs"][(place,side)]
        curve=item["curve"]
        foot=item["foot_center"]
        width,depth=item["foot_size"][:2]
        source_upper=curve[0]
        source_mid=curve[1]
        source_end=curve[-1]
        sign=-1 if side=="L" else 1
        cx=(xs[i]+xs[i+1])*.5
        cy=(ys[j]+ys[j+1])*.5
        # Last rod ring is stretched down to the foot without a disconnected cap;
        # integrated rubber shoe expands as a continuous extrusion from the steel.
        sections=[
         (sign*abs(source_upper[0]),source_upper[1],.365,.033,.034),
         (source_mid[0],source_mid[1],source_mid[2],.029,.029),
         (source_end[0],source_end[1],.066,.028,.028),
         (foot[0],foot[1],.050,.033,.034),
         (foot[0],foot[1],.041,max(.059,width*.85),max(.048,depth*.83)),
         (foot[0],foot[1],.033,width,depth),
         (foot[0],foot[1],0.0,width,depth)]
        ident=10+(0 if place=="FRONT" else 2)+(0 if side=="L" else 1)
        extrude_quad(cell(bottom,i,j,True),sections,ident,lambda s,z:1 if s>=4 else 0)

    for (i,j),side in back_cells.items():
        path=wire["backs"][side]
        sign=-1 if side=="L" else 1
        section=[
         (path[0][0],.214,.53,.034,.032),
         (path[-2][0],path[-2][1],path[-2][2],.028,.028),
         (path[-1][0],path[-1][1],path[-1][2],.030,.027),
         (path[-1][0],path[-1][1],.875,.034,.029)]
        extrude_quad(cell(top,i,j),section,20 if side=="L" else 21,lambda s,z:0)
    for (i,j),side in arm_cells.items():
        path=wire["arms"][side]
        final=path[-1]
        sign=-1 if side=="L" else 1
        section=[
         (sign*.226,-.044,.51,.037,.034),
         (sign*.256,-.050,.566,.030,.030),
         (final[0],final[1],.612,.027,.029),
         (final[0],final[1],.636,.027,.030)]
        extrude_quad(cell(top,i,j),section,30 if side=="L" else 31,lambda s,z:0)

    name=mesh_name or root.name+"__V317_ONE_PIECE_EXTRUDED_FRAME"
    if name in bpy.data.objects:
        raise ValueError("Already exists: "+name)
    mesh=bpy.data.meshes.new(name+"_GEO")
    mesh.from_pydata(verts,[],faces);mesh.update(calc_edges=True)
    mesh.materials.append(_materials()[0]);mesh.materials.append(_materials()[1])
    for poly,material in zip(mesh.polygons,materials):poly.material_index=material
    tag=mesh.attributes.new("gf_part_id","INT","FACE")
    for poly,index in zip(mesh.polygons,labels):tag.data[poly.index].value=index
    uv=mesh.uv_layers.new(name="GF_METRIC_PROJECTION_UV")
    for p in mesh.polygons:
        normal=p.normal
        if abs(normal.z)>=max(abs(normal.x),abs(normal.y)):
            axis=(0,1)
        elif abs(normal.x)>=abs(normal.y):
            axis=(1,2)
        else:
            axis=(0,2)
        for loop_id in p.loop_indices:
            xyz=mesh.vertices[mesh.loops[loop_id].vertex_index].co
            uv.data[loop_id].uv=(xyz[axis[0]]*3.5,xyz[axis[1]]*3.5)
    bm=bmesh.new();bm.from_mesh(mesh);bm.verts.ensure_lookup_table()
    bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces))
    for e in bm.edges:
        if len(e.link_faces)!=2:
            e.seam=True
        else:
            n0,n1=e.link_faces[0].normal,e.link_faces[1].normal
            e.seam=(n0.angle(n1) > math.radians(47) or e.link_faces[0].material_index!=e.link_faces[1].material_index)
    visited=set();components=0
    for origin in bm.verts:
        if origin in visited:continue
        components+=1
        dq=[origin]
        while dq:
            cur=dq.pop()
            if cur in visited:continue
            visited.add(cur)
            for edge in cur.link_edges:
                nxt=edge.other_vert(cur)
                if nxt not in visited:dq.append(nxt)
    invalid_edges=[e for e in bm.edges if not e.is_manifold]
    zero_faces=[f for f in bm.faces if f.calc_area()<1e-9]
    volume=bm.calc_volume(signed=True) if not invalid_edges else 0
    if components!=1 or invalid_edges or zero_faces:
        reasons=(components,len(invalid_edges),len(zero_faces))
        bm.free();bpy.data.meshes.remove(mesh)
        raise RuntimeError("Failed connected watertight manifold QA: "+repr(reasons))
    if volume<0:
        bmesh.ops.reverse_faces(bm,faces=list(bm.faces))
    bm.to_mesh(mesh);bm.free();mesh.update()
    obj=bpy.data.objects.new(name,mesh)
    coll.objects.link(obj);obj.parent=root
    obj["gf_construction"]="Wireframe quad grid and scanned curve centerlines -> face extrusion -> 1 manifold"
    obj["gf_part_map"]='0 seat hub; 10-13 legs with integrated feet; 20-21 back uprights; 30-31 arm uprights'
    obj["gf_uv"]="GF_METRIC_PROJECTION_UV; seams at >=47 degrees and material borders"
    obj["gf_qa"]="CONNECTED_COMPONENTS_1; CLOSED_MANIFOLD_0_BOUNDARIES; 4 integral shoes"
    bevel=obj.modifiers.new('V317_PROCEDURAL_FILLET','BEVEL')
    bevel.width=.0027;bevel.segments=3
    obj.modifiers.new('V317_WEIGHTED_NORMALS','WEIGHTED_NORMAL')
    return obj,dict(vertices=len(mesh.vertices),faces=len(mesh.polygons),components=components,nonmanifold=0,signed_volume=abs(volume),part_ids=sorted(set(labels)))

def hide_legacy_structure(root):
    suffixes=["SEAT_UNDERCARRIAGE","FRONT_SEAT_CROSSMEMBER","REAR_SEAT_CROSSMEMBER"]
    for placement in ("FRONT","REAR"):
        for side in ("L","R"):
            suffixes.extend([placement+"_LEG_"+side,placement+"_FOOT_"+side])
    for side in ("L","R"):
        suffixes.extend(["BACKREST_SUPPORT_"+side,"ARM_BRACKET_"+side])
    hidden=[]
    for suffix in suffixes:
        o=bpy.data.objects.get(root.name+"__"+suffix)
        if o:
            o["gf_v317_original_hidden"]=True
            o.hide_set(True)
            o.hide_render=True
            hidden.append(o.name)
    return hidden

class GF_OT_extrude_connected_chair_v317(bpy.types.Operator):
    """V317: rebuild one connected chair frame from the existing V316 scanned wireframe"""
    bl_idname = "garment_forge.extrude_connected_chair_v317"
    bl_label = "Extrude Connected Chair Frame (V317)"
    bl_description = "Selected V316 chair: scan frame curves, extrude one manifold with integral feet, pack UV and preserve old parts"
    bl_options = {"REGISTER", "UNDO"}

    @classmethod
    def poll(cls, context):
        selected = context.active_object
        parent = selected if selected and selected.name.startswith("V316_CHAIR_") and selected.name.endswith("_ROOT") else (selected.parent if selected else None)
        return bool(parent and parent.name.startswith("V316_CHAIR_") and parent.name.endswith("_ROOT"))

    def execute(self, context):
        selected = context.active_object
        root = selected if selected.name.startswith("V316_CHAIR_") and selected.name.endswith("_ROOT") else selected.parent
        if not root:
            self.report({"ERROR"}, "V316 chair root not selected")
            return {"CANCELLED"}
        target_name = root.name + "__V317_ONE_PIECE_EXTRUDED_FRAME"
        if target_name in bpy.data.objects:
            self.report({"WARNING"}, "Connected frame already exists; no duplicate was created")
            return {"CANCELLED"}
        old_active = context.view_layer.objects.active
        old_selected = list(context.selected_objects)
        created = None
        try:
            scan = scan_original_wireframe(root)
            if len(scan["legs"]) != 4:
                raise ValueError("Need four calibrated original leg centerlines")
            target_collection = bpy.data.collections.get("MWBS_V316_RECEPTION_QA")
            if target_collection is None:
                raise ValueError("V316 staging collection missing")
            created, metrics = create_connected_frame(root, target_collection, scan, target_name)
            if metrics["components"] != 1 or metrics["nonmanifold"] != 0:
                raise ValueError("Connected mesh topology QA failed")
            # Force dependency graph update after parenting before world-space QA.
            context.view_layer.update()
            indices = created.data.attributes["gf_part_id"]
            for part in (10,11,12,13):
                polygons = [p for p in created.data.polygons if indices.data[p.index].value == part]
                if not polygons:
                    raise ValueError("Foot branch missing: "+str(part))
                zmin = min((created.matrix_world @ created.data.vertices[k].co).z
                           for p in polygons for k in p.vertices)
                floor_z = root.matrix_world.translation.z
                if abs(zmin-floor_z) > 0.001:
                    raise ValueError("Foot branch deviates from specified root floor height")
            bpy.ops.object.select_all(action="DESELECT")
            created.select_set(True)
            context.view_layer.objects.active = created
            bpy.ops.object.mode_set(mode="EDIT")
            bpy.ops.mesh.select_all(action="SELECT")
            result = bpy.ops.uv.smart_project(angle_limit=1.15191734,
                           island_margin=0.018, margin_method="SCALED",scale_to_bounds=True)
            bpy.ops.object.mode_set(mode="OBJECT")
            if "FINISHED" not in result:
                raise ValueError("UV unwrap did not finish")
            created.data.uv_layers.active.name = "GF_PACKED_UV_V317"
            created["gf_v317_pre_export"] = "HOLD_VISUAL_MULTIVIEW_QA"
            hidden = hide_legacy_structure(root)
            root["gf_v317_connected_frame"] = created.name
            root["gf_v317_source_hidden_count"] = len(hidden)
            self.report({"INFO"}, "Connected V317 frame created; UV packed, old parts preserved, export QA still HOLD")
            return {"FINISHED"}
        except Exception as e:
            if context.mode != "OBJECT":
                try: bpy.ops.object.mode_set(mode="OBJECT")
                except Exception: pass
            if created is not None and created.name in bpy.data.objects:
                mesh = created.data
                bpy.data.objects.remove(created,do_unlink=True)
                if mesh and mesh.users == 0: bpy.data.meshes.remove(mesh)
            self.report({"ERROR"}, "V317: "+str(e)[:200])
            return {"CANCELLED"}
        finally:
            if context.mode == "OBJECT":
                bpy.ops.object.select_all(action="DESELECT")
                for ob in old_selected:
                    if ob.name in bpy.data.objects: ob.select_set(True)
                if old_active and old_active.name in bpy.data.objects:
                    context.view_layer.objects.active = old_active

if __name__=="__main__":
    root=bpy.data.objects["V316_CHAIR_01_ROOT"]
    coll=bpy.data.collections["MWBS_V316_RECEPTION_QA"]
    scan=scan_original_wireframe(root)
    obj,metrics=create_connected_frame(root,coll,scan)
    print("GF_V317_EXTRUDED_FRAME",obj.name,metrics)
