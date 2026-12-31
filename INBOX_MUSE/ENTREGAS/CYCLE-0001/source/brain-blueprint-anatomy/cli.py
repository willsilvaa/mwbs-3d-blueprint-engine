"""CLI: python -B BLUEPRINT_ENGINE/cli.py create|compile|check|approval-status
Never touches Blender/Unity scenes or global factory folders.
"""
import argparse
import json
import sys
from pathlib import Path
import engine

ROOT=Path(__file__).resolve().parent
PROJECTS=ROOT/"projects"

def project_dir(project_id):
    name=engine.ident(project_id)
    path=PROJECTS/name
    if path.is_symlink():raise ValueError("project path is a symlink")
    return path

def strict_load(path):
    if not path.is_file() or path.is_symlink():raise ValueError("project spec missing or not a regular file")
    return json.loads(path.read_text(encoding="utf-8-sig"))

def execute(args):
    if args.action=="create":
        path=project_dir(args.id)
        if path.exists():raise FileExistsError("project exists: "+str(path))
        spec=engine.example(args.kind)
        spec["project_id"]=args.id
        spec["label"]=args.label or args.id
        if args.task_sha:
            if len(args.task_sha)!=64 or not all(c in "0123456789abcdef" for c in args.task_sha):
                raise ValueError("task sha256 must be 64 lowercase hex characters")
            spec["task_sha256"]=args.task_sha
        if not args.demo:
            spec["stage"]="DRAFT"
            spec["references"]=[]
            spec["measurement_evidence"]="unmeasured"
        out=engine.save_spec_bundle(spec,path)
        print("BLUEPRINT_CREATED",str(path),"stage",spec["stage"],
              "parts",len(out["parts"]),"production",out["gates"]["production_build"])
        return
    path=project_dir(args.id)
    spec=strict_load(path/"spec.json")
    if spec["project_id"]!=args.id:raise ValueError("foreign project spec")
    if args.action=="compile":
        result=engine.save_spec_bundle(spec,path)
        print("BLUEPRINT_COMPILED",args.id,result["bundle_sha256"],
              "reference_holds",len(result["gates"]["holds"]))
    if args.action=="check":
        result=strict_load(path/"blueprint.json")
        engine.verify_bundle(result)
        if engine.sha(spec)!=result["spec_sha256"]:
            raise ValueError("spec revised after blueprint: run compile before preview")
        print("BLUEPRINT_CHECK_PASS",args.id,"parts",len(result["parts"]),
              "production",result["gates"]["production_build"],
              "reference_holds",len(result["gates"]["holds"]))
    if args.action=="approval-status":
        result=strict_load(path/"blueprint.json")
        engine.verify_bundle(result)
        approved=path/"review_approval.json"
        if not approved.exists():
            print("BLUEPRINT_HOLD",args.id,"missing independent review_approval.json");return
        review=strict_load(approved)
        ok=(review.get("schema")=="mwbs.blueprint.review.v1"
            and review.get("decision")=="APPROVED"
            and review.get("project_id")==args.id
            and review.get("bundle_sha256")==result["bundle_sha256"]
            and not result["gates"]["holds"])
        print("BLUEPRINT_REVIEW","PASS" if ok else "HOLD",args.id,
              "production release still requires independent geometry/visual QA")

def main():
    p=argparse.ArgumentParser()
    p.add_argument("action",choices=("create","compile","check","approval-status"))
    p.add_argument("--kind",choices=engine.KINDS)
    p.add_argument("--id",required=True)
    p.add_argument("--label",default="")
    p.add_argument("--demo",action="store_true",help="provisional parameters for isolated demonstration only")
    p.add_argument("--task-sha",default="")
    args=p.parse_args()
    if args.action=="create" and not args.kind:p.error("create requires --kind")
    execute(args)
if __name__=="__main__":
    try:main()
    except Exception as exc:
        print("BLUEPRINT_ERROR",type(exc).__name__,str(exc))
        sys.exit(4)
