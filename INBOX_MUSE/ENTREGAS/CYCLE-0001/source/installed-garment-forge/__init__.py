bl_info = {
    "name": "Garment Forge",
    "author": "Garment Forge project",
    "version": (0, 2, 3),
    "blender": (3, 6, 0),
    "location": "View3D > Sidebar > Garment Forge",
    "description": "Perfil corporal e protótipo procedural de vestuário",
    "category": "Mesh",
}
import bpy, json, math
from bpy_extras.io_utils import ExportHelper
from mathutils import Vector
from .gf_reconstruction_bridge import GF_OT_import_reconstruction_job
from .gf_motion_bridge import GF_OT_import_motion_take
from .gf_motion_import_v315 import GF_OT_import_motion_v315
from .gf_connected_extrusion_v317 import GF_OT_extrude_connected_chair_v317
from .gf_anime_mblab_v320 import GF_OT_anime_mblab_init_v320, GF_OT_anime_mblab_stylize_v320
from .gf_anime_head_v322 import GF_OT_anime_wireframe_scan_v321, GF_OT_anime_build_from_wireframe_v321
from .gf_tools_ui_v315 import GF_OT_web_reconstruct_v315, GF_OT_scan_motion_video_v315, GF_OT_import_latest_motion_v315

def active_mesh(context):
    obj = context.active_object
    if obj is None or obj.type != 'MESH':
        raise RuntimeError("Selecione a malha corporal (MESH).")
    return obj

class GF_OT_body_profile(bpy.types.Operator):
    bl_idname = "garment_forge.body_profile"
    bl_label = "Build Body Profile"
    def execute(self, context):
        try:
            obj = active_mesh(context)
            pts = [obj.matrix_world @ Vector(c) for c in obj.bound_box]
            lo = [min(p[i] for p in pts) for i in range(3)]
            hi = [max(p[i] for p in pts) for i in range(3)]
            profile = {"schema_version":"0.1.0","object_name":obj.name,
              "source":"BLENDER_MESH_BOUNDING_BOX",
              "dimensions":{"x":hi[0]-lo[0],"y":hi[1]-lo[1],"z":hi[2]-lo[2]},
              "bounds_world":{"min":lo,"max":hi},"landmarks":{},"measurements":{},
              "warning":"Perfil inicial por bounding box; não contém ainda landmarks anatômicos nem circunferências."}
            context.scene.gf_body_profile = json.dumps(profile, indent=2)
            self.report({'INFO'}, "Perfil básico salvo na cena. Confira escala e orientação.")
            return {'FINISHED'}
        except Exception as e:
            self.report({'ERROR'}, str(e)); return {'CANCELLED'}

class GF_OT_tshirt_proto(bpy.types.Operator):
    bl_idname = "garment_forge.tshirt_prototype"
    bl_label = "Generate T-shirt Prototype"
    def execute(self, context):
        try:
            body = active_mesh(context)
            pts = [body.matrix_world @ Vector(c) for c in body.bound_box]
            lo = [min(p[i] for p in pts) for i in range(3)]
            hi = [max(p[i] for p in pts) for i in range(3)]
            h = hi[2]-lo[2]
            if h <= 0: raise RuntimeError("Altura inválida; verifique a escala.")
            cx, cy = (lo[0]+hi[0])/2, (lo[1]+hi[1])/2
            rx, ry = max((hi[0]-lo[0])*0.24,0.02), max((hi[1]-lo[1])*0.58,0.02)
            z0, z1 = lo[2]+h*0.48, lo[2]+h*0.82
            n, rings = 32, 8
            verts, faces = [], []
            for j in range(rings):
                t=j/(rings-1); z=z0+(z1-z0)*t; s=1.0+0.06*(0.5-t)
                for i in range(n):
                    a=2*math.pi*i/n
                    verts.append((cx+rx*s*math.cos(a),cy+ry*s*math.sin(a),z))
            for j in range(rings-1):
                for i in range(n):
                    a=j*n+i; b=j*n+(i+1)%n
                    faces.append((a,b,b+n,a+n))
            me=bpy.data.meshes.new("GF_TShirtPrototype_Mesh"); me.from_pydata(verts,[],faces); me.update()
            ob=bpy.data.objects.new("GF_TShirtPrototype_NOT_FINAL",me); context.collection.objects.link(ob)
            ob["garment_forge_status"]="PROTOTYPE_NOT_FITTED"
            ob["warning"]="Envelope aproximado: sem análise da imagem, mangas, painéis, colisão ou pesos validados."
            sol=ob.modifiers.new("Prototype thickness","SOLIDIFY"); sol.thickness=0.003
            ob.modifiers.new("Weighted normals","WEIGHTED_NORMAL")
            self.report({'WARNING'},"Protótipo-envelope criado; não é roupa final nem está validado.")
            return {'FINISHED'}
        except Exception as e:
            self.report({'ERROR'},str(e)); return {'CANCELLED'}


class GF_OT_body_scan_guides(bpy.types.Operator):
    bl_idname = "garment_forge.body_scan_guides"
    bl_label = "Analyze Body + Build Wireframe Guides"
    bl_description = "Creates a non-destructive wireframe guide and preliminary clothing zones"
    bl_options = {'REGISTER', 'UNDO'}

    def execute(self, context):
        try:
            body = active_mesh(context)
            depsgraph = context.evaluated_depsgraph_get()
            evaluated = body.evaluated_get(depsgraph)
            mesh = bpy.data.meshes.new_from_object(evaluated, depsgraph=depsgraph)
            if not mesh.vertices:
                bpy.data.meshes.remove(mesh)
                raise RuntimeError("A malha avaliada não contém vértices.")
            world = body.matrix_world.copy()
            coords = [world @ v.co for v in mesh.vertices]
            lo = [min(v[i] for v in coords) for i in range(3)]
            hi = [max(v[i] for v in coords) for i in range(3)]
            height = hi[2] - lo[2]
            if height <= 1e-6:
                bpy.data.meshes.remove(mesh)
                raise RuntimeError("Altura corporal inválida. Este primeiro módulo pressupõe Z como eixo vertical.")

            root = bpy.data.collections.get("GF_BODY_SCAN_GUIDES")
            if root is None:
                root = bpy.data.collections.new("GF_BODY_SCAN_GUIDES")
                context.scene.collection.children.link(root)
            # Keep previous guide generations; create a uniquely named result collection.
            result = bpy.data.collections.new("BodyScan_" + body.name)
            root.children.link(result)

            guide = bpy.data.objects.new("BODY_WIREFRAME_GUIDE", mesh)
            result.objects.link(guide)
            guide.matrix_world = world
            guide.display_type = 'WIRE'
            guide.show_in_front = True
            guide.hide_select = True
            guide["source_object"] = body.name
            guide["status"] = "GUIDE_ONLY_NOT_ANATOMICAL_SCAN"
            guide["coordinate_assumption"] = "Z_UP"

            # Height bands are intentionally preliminary; they are not semantic anatomy segmentation.
            zones = [
                ("HEAD_NECK_APPROX", 0.78, 1.00),
                ("TORSO_APPROX", 0.48, 0.80),
                ("PELVIS_APPROX", 0.38, 0.53),
                ("LEGS_APPROX", 0.05, 0.42),
                ("FEET_APPROX", 0.00, 0.10),
            ]
            def add_ring(name, z):
                corners = [(lo[0],lo[1],z),(hi[0],lo[1],z),(hi[0],hi[1],z),(lo[0],hi[1],z)]
                cu = bpy.data.curves.new(name, 'CURVE')
                cu.dimensions = '3D'
                cu.bevel_depth = max(height * 0.001, 0.0005)
                cu.bevel_resolution = 0
                sp = cu.splines.new('POLY')
                sp.points.add(3)
                for point, co in zip(sp.points, corners):
                    point.co = (*co, 1.0)
                sp.use_cyclic_u = True
                ob = bpy.data.objects.new(name, cu)
                result.objects.link(ob)
                ob["status"] = "BOUNDING_BOX_REFERENCE_NOT_BODY_CONTOUR"
                return ob

            for zone_name, start, end in zones:
                z0 = lo[2] + height * start
                z1 = lo[2] + height * end
                add_ring("ZONE_" + zone_name + "_LOW", z0)
                add_ring("ZONE_" + zone_name + "_HIGH", z1)
                marker = bpy.data.objects.new("ZONE_LABEL_" + zone_name, None)
                result.objects.link(marker)
                marker.empty_display_type = 'PLAIN_AXES'
                marker.empty_display_size = max(height * 0.025, 0.01)
                marker.location = ((lo[0]+hi[0])*0.5, (lo[1]+hi[1])*0.5, (z0+z1)*0.5)
                marker["zone"] = zone_name
                marker["status"] = "APPROXIMATE_HEIGHT_BAND_REQUIRES_ANATOMICAL_LANDMARKS"

            profile = {
                "schema_version": "0.2.0", "object_name": body.name,
                "source": "EVALUATED_BLENDER_MESH",
                "coordinate_frame": {"vertical_axis": "Z", "world_space": True},
                "bounds_world": {"min": lo, "max": hi},
                "dimensions": {"x": hi[0]-lo[0], "y": hi[1]-lo[1], "z": height},
                "zones": [{"name": n, "z_min_fraction": a, "z_max_fraction": b, "provenance": "DEFAULT_APPROXIMATION"} for n,a,b in zones],
                "limitations": ["Height bands are not anatomical segmentation.", "No body circumferences or joint landmarks are measured yet.", "Requires Z-up body orientation.", "Original body mesh is not modified."]
            }
            context.scene.gf_body_profile = json.dumps(profile, indent=2)
            self.report({'WARNING'}, "Wireframe e zonas preliminares criados. Confira orientação e limites; não é scan anatômico final.")
            return {'FINISHED'}
        except Exception as e:
            self.report({'ERROR'}, str(e))
            return {'CANCELLED'}


class GF_OT_export_body_profile(bpy.types.Operator, ExportHelper):
    bl_idname = "garment_forge.export_body_profile"
    bl_label = "Export Body Profile JSON"
    filename_ext = ".json"
    filter_glob: bpy.props.StringProperty(default="*.json", options={"HIDDEN"})

    def execute(self, context):
        raw = context.scene.gf_body_profile
        if not raw:
            self.report({'ERROR'}, "Execute primeiro a análise corporal para gerar o perfil.")
            return {'CANCELLED'}
        try:
            data = json.loads(raw)
            with open(self.filepath, "w", encoding="utf-8") as f:
                json.dump(data, f, ensure_ascii=False, indent=2)
            self.report({'INFO'}, "BodyProfile JSON exportado.")
            return {'FINISHED'}
        except Exception as e:
            self.report({'ERROR'}, str(e))
            return {'CANCELLED'}

class GF_PT_panel(bpy.types.Panel):
    bl_label="Garment Forge"; bl_idname="GF_PT_panel"
    bl_space_type='VIEW_3D'; bl_region_type='UI'; bl_category="Garment Forge"
    def draw(self,context):
        l=self.layout
        l.label(text="Selecione o mesh corporal")
        l.operator("garment_forge.body_profile",icon='MESH_DATA')
        l.operator("garment_forge.body_scan_guides",icon='MOD_WIREFRAME')
        l.operator("garment_forge.export_body_profile",icon='EXPORT')
        l.operator("garment_forge.tshirt_prototype",icon='MOD_CLOTH')
        l.separator()
        l.label(text="Reconstruction: reviewed loops JSON")
        l.operator("garment_forge.import_reconstruction_job", icon='MOD_WIREFRAME')
        l.label(text="Pesquisa web/visão: NÃO implementadas", icon='INFO')
        l.separator()
        l.label(text="V315 Internet -> Wireframe")
        l.prop(context.scene, "gf_recon_query", text="Search")
        l.prop(context.scene, "gf_recon_front_file", text="Front (optional)")
        l.prop(context.scene, "gf_recon_side_file", text="Side (optional)")
        l.prop(context.scene, "gf_recon_height_m", text="Height m (0=normalized)")
        l.operator("garment_forge.web_reconstruct_v315", icon='MOD_WIREFRAME')
        l.label(text="2.5D silhouette loft; manual QA", icon='INFO')
        l.separator()
        l.label(text="V317: Wireframe to Single Mesh")
        l.operator("garment_forge.extrude_connected_chair_v317", text="Extrude Connected Frame", icon='MOD_WIREFRAME')
        l.label(text="Select V316 chair root; feet integrated", icon='INFO')
        l.separator()
        l.label(text="V315 Video Motion Scanner")
        l.prop(context.scene, "gf_motion_model_file", text="Pose model (optional)")
        row=l.row(align=True)
        a=row.operator("garment_forge.scan_motion_video_v315",text="Human",icon='ARMATURE_DATA')
        a.mode="POSE"
        b=row.operator("garment_forge.scan_motion_video_v315",text="Object",icon='OBJECT_DATA')
        b.mode="RIGID"
        l.prop(context.scene,"gf_motion_scale",text="Motion scale")
        l.operator("garment_forge.import_latest_motion_v315", icon='ACTION')
        l.operator("garment_forge.import_motion_v315", text="Import MotionTake JSON",icon='IMPORT')
        l.prop(context.scene,"gf_external_python",text="External Python (opt)")
        l.label(text="Preview / QA required; no production export",icon='INFO')
        l.separator()
        l.label(text="V321: MB-Lab Neck -> Anime Head")
        l.prop(context.scene,"gf_v321_head_height",text="Anime head height (m)")
        l.prop(context.scene,"gf_v321_front_image",text="Front head crop (opt)")
        l.prop(context.scene,"gf_v321_side_image",text="Side head crop (opt)")
        l.operator("garment_forge.anime_wireframe_scan_v321",text="1 Scan Complete Head Wireframe",icon='MOD_WIREFRAME')
        l.operator("garment_forge.anime_build_from_wireframe_v321",text="2 Extrude Head from Wireframe",icon='MOD_SKIN')
        l.label(text="Neck observed; head guide parametric until front/side refs",icon='INFO')
        l.separator()
        l.label(text="V320 Legacy Anime Stylization (fallback)")
        l.prop(context.scene,"gf_anime_head_ratio",text="Heads ratio")
        l.prop(context.scene,"gf_anime_head_scale",text="Head scale min")
        l.prop(context.scene,"gf_anime_eye_scale",text="Anime eye scale")
        l.prop(context.scene,"gf_anime_jaw_narrow",text="Jaw taper")
        l.prop(context.scene,"gf_anime_make_hair",text="Hair cap preview")
        l.operator("garment_forge.anime_mblab_init_v320",text="Create MB-Lab Body (Staging)",icon='ARMATURE_DATA')
        l.operator("garment_forge.anime_mblab_stylize_v320",text="Build Anime from MB-Lab Copy",icon='MOD_WIREFRAME')
        l.label(text="Isolated GF_V320 scene; no export QA yet",icon='INFO')

classes=(GF_OT_body_profile,GF_OT_body_scan_guides,GF_OT_export_body_profile,GF_OT_tshirt_proto,GF_OT_import_reconstruction_job,GF_OT_import_motion_take,GF_OT_import_motion_v315,GF_OT_web_reconstruct_v315,GF_OT_scan_motion_video_v315,GF_OT_import_latest_motion_v315,GF_OT_extrude_connected_chair_v317,GF_OT_anime_mblab_init_v320,GF_OT_anime_mblab_stylize_v320,GF_OT_anime_wireframe_scan_v321,GF_OT_anime_build_from_wireframe_v321,GF_PT_panel)
def register():
    for c in classes: bpy.utils.register_class(c)
    bpy.types.Scene.gf_body_profile=bpy.props.StringProperty(default="",options={'HIDDEN'})
    bpy.types.Scene.gf_recon_query=bpy.props.StringProperty(name="Search reference",default="")
    bpy.types.Scene.gf_recon_front_file=bpy.props.StringProperty(name="Front image",default="",subtype="FILE_PATH")
    bpy.types.Scene.gf_recon_side_file=bpy.props.StringProperty(name="Side image",default="",subtype="FILE_PATH")
    bpy.types.Scene.gf_recon_height_m=bpy.props.FloatProperty(name="Reference height",default=0.0,min=0.0,max=20.0)
    bpy.types.Scene.gf_recon_last_job=bpy.props.StringProperty(default="",options={'HIDDEN'})
    bpy.types.Scene.gf_motion_model_file=bpy.props.StringProperty(name="MediaPipe pose model",default="",subtype="FILE_PATH")
    bpy.types.Scene.gf_motion_last_job=bpy.props.StringProperty(default="",options={'HIDDEN'})
    bpy.types.Scene.gf_motion_job_info=bpy.props.StringProperty(default="",options={'HIDDEN'})
    bpy.types.Scene.gf_external_python=bpy.props.StringProperty(name="Isolated Python",default="",subtype="FILE_PATH")
    bpy.types.Scene.gf_motion_scale=bpy.props.FloatProperty(name="Motion projection scale",default=1.0,min=0.001,max=100.0)
    bpy.types.Scene.gf_v321_head_height=bpy.props.FloatProperty(name="Anime head height",default=.288,min=.23,max=.37)
    bpy.types.Scene.gf_v321_front_image=bpy.props.StringProperty(name="Anime head front image",default="",subtype="FILE_PATH")
    bpy.types.Scene.gf_v321_side_image=bpy.props.StringProperty(name="Anime head side image",default="",subtype="FILE_PATH")
    bpy.types.Scene.gf_anime_head_ratio=bpy.props.FloatProperty(name="Head / body proportion",default=6.4,min=4.5,max=10.0)
    bpy.types.Scene.gf_anime_head_scale=bpy.props.FloatProperty(name="Head scale minimum",default=1.12,min=1.0,max=1.4)
    bpy.types.Scene.gf_anime_eye_scale=bpy.props.FloatProperty(name="Eye size",default=1.13,min=1.0,max=1.3)
    bpy.types.Scene.gf_anime_jaw_narrow=bpy.props.FloatProperty(name="Jaw taper",default=.10,min=0.0,max=.25)
    bpy.types.Scene.gf_anime_make_hair=bpy.props.BoolProperty(name="Hair preview",default=True)
def unregister():
    for name in ("gf_body_profile","gf_recon_query","gf_recon_front_file","gf_recon_side_file","gf_recon_height_m","gf_recon_last_job","gf_motion_model_file","gf_motion_last_job","gf_motion_job_info","gf_external_python","gf_motion_scale","gf_v321_head_height","gf_v321_front_image","gf_v321_side_image","gf_anime_head_ratio","gf_anime_head_scale","gf_anime_eye_scale","gf_anime_jaw_narrow","gf_anime_make_hair"):
        if hasattr(bpy.types.Scene,name): delattr(bpy.types.Scene,name)
    for c in reversed(classes): bpy.utils.unregister_class(c)
if __name__=="__main__": register()
