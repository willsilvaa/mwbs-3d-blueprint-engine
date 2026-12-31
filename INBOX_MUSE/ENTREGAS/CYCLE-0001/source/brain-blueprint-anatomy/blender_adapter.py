"""Blender 5.2/Mixar preview adapter: creates only one named scaffold collection.
Requires a separate project scene or headless Blender. Never exports/edits Unity.
Uses Mesh.from_pydata and Mesh.validate, not bpy.ops mesh creation.
"""
import json
from pathlib import Path
from . import engine

PREFIX="MWBS_BLUEPRINT__"

def load_blueprint(project_id):
    root=Path(__file__).resolve().parent
    pid=engine.ident(project_id)
    path=root/"projects"/pid
    if path.is_symlink():raise ValueError("symlink projects forbidden")
    bundle=json.loads((path/"blueprint.json").read_text(encoding="utf-8-sig"))
    spec=json.loads((path/"spec.json").read_text(encoding="utf-8-sig"))
    engine.verify_bundle(bundle)
    if engine.sha(spec)!=bundle["spec_sha256"]:
        raise ValueError("spec changed after compilation; regenerate first")
    if bundle["project_id"]!=pid:raise ValueError("project ID mismatch")
    return bundle

def build_preview(bpy,project_id,scene=None):
    scene=scene or bpy.context.scene
    brain=Path(__file__).resolve().parents[1]
    if not bpy.app.background:
        marker=str(scene.get("MWBS_BRAIN_CANONICAL",""))
        if marker!=str(brain):
            raise PermissionError("Blueprint preview restricted to marked Unity BR_Brain scene")
        # A preview in the user's live window must belong to the current task.
        import json
        active_path=brain/"AUTO_TOOLING"/"active_task.json"
        active=json.loads(active_path.read_text(encoding="utf-8-sig"))
        if active.get("status")!="active" or active.get("blueprint_project_id")!=project_id:
            raise PermissionError("Preview project does not match current active modeling task")
    b=load_blueprint(project_id)
    collection_name=PREFIX+project_id
    existing=bpy.data.collections.get(collection_name)
    if existing:
        if existing.get("MWBS_BLUEPRINT_SHA")!=b["bundle_sha256"]:
            raise ValueError("Existing preview differs; no implicit overwrite")
        return {"reused":True,"objects":len(existing.objects),"collection":collection_name,"bundle_sha256":b["bundle_sha256"]}
    collection=bpy.data.collections.new(collection_name)
    scene.collection.children.link(collection)
    created=[]
    try:
        collection["MWBS_BLUEPRINT_SHA"]=b["bundle_sha256"]
        collection["MWBS_PROJECT_ID"]=project_id
        collection["MWBS_PREVIEW_ONLY"]=True
        collection["MWBS_PRODUCTION_APPROVED"]=False
        for part in b["parts"]:
            name="BP_"+project_id+"_"+part["id"]
            if bpy.data.objects.get(name):raise ValueError("Object name collision: "+name)
            mesh=bpy.data.meshes.new(name+"_mesh")
            mesh.from_pydata(part["vertices"],part["edges"],part["faces"])
            invalid=mesh.validate(verbose=False)
            mesh.update()
            if invalid or len(mesh.vertices)!=len(part["vertices"]):
                bpy.data.meshes.remove(mesh)
                raise RuntimeError("Mesh validate found bad scaffold: "+part["id"])
            obj=bpy.data.objects.new(name,mesh)
            collection.objects.link(obj)
            created.append(obj)
            obj.display_type="WIRE"
            obj.show_wire=True
            obj.show_all_edges=True
            obj["MWBS_PART_ID"]=part["id"]
            obj["MWBS_TOPOLOGY_CONNECTION"]=part["connection"]
            obj["MWBS_MOVING"]=part["moving"]
            obj["MWBS_REFERENCE_ONLY"]=True
        observed={"parts":[{"id":o["MWBS_PART_ID"],
                            "vertices":[list(v.co) for v in o.data.vertices],
                            "edges":[list(e.vertices) for e in o.data.edges],
                            "faces":[list(poly.vertices) for poly in o.data.polygons]}
                           for o in created]}
        compare=engine.compare_candidate(b,observed,tolerance=1e-6)
        if not compare["geometry_pass"]:
            raise RuntimeError("Created preview deviates from blueprint: "+str(compare))
        return {"reused":False,"objects":len(created),"collection":collection_name,
                "bundle_sha256":b["bundle_sha256"],"geometry_comparison":compare}
    except Exception:
        for o in created:
            mesh=o.data
            bpy.data.objects.remove(o,do_unlink=True)
            if mesh.users==0:bpy.data.meshes.remove(mesh)
        bpy.data.collections.remove(collection)
        raise
