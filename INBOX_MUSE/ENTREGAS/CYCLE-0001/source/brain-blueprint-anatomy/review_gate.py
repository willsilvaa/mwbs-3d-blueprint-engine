"""Independent preconstruction review gate for the current Brain task.
Approval is never issued by this script; it only verifies existing user evidence.
"""
import argparse
import hashlib
import json
import sys
from pathlib import Path
import engine

BRAIN=Path(__file__).resolve().parents[1]
AUTO=BRAIN/"AUTO_TOOLING"
ROOT=Path(__file__).resolve().parent/"projects"

def _verified_local_evidence(project_dir,record,role):
    """Require locally inspectable, immutable-by-hash evidence for a verified claim."""
    relative=record.get("file","")
    expected=record.get("sha256","")
    if not isinstance(relative,str) or not relative or not isinstance(expected,str):
        raise ValueError(role+": evidence file and SHA-256 required")
    if len(expected)!=64 or any(c not in "0123456789abcdef" for c in expected):
        raise ValueError(role+": evidence SHA-256 malformed")
    local=Path(relative)
    if local.is_absolute() or ".." in local.parts:
        raise ValueError(role+": evidence path cannot escape its project")
    canonical=project_dir.resolve(strict=True)
    target=(project_dir/local).resolve(strict=True)
    if not target.is_relative_to(canonical) or not target.is_file():
        raise ValueError(role+": evidence must be a regular file within this blueprint project")
    checksum=hashlib.sha256(target.read_bytes()).hexdigest()
    if checksum!=expected:
        raise ValueError(role+": evidence checksum mismatch")
    return target

def inspect():
    active=json.loads((AUTO/"active_task.json").read_text(encoding="utf-8-sig"))
    if active.get("status")!="active":raise ValueError("task must be active")
    project_id=engine.ident(active.get("blueprint_project_id",""))
    p=ROOT/project_id
    if p.is_symlink():raise ValueError("symlink blueprint project denied")
    spec=json.loads((p/"spec.json").read_text(encoding="utf8"))
    blueprint=json.loads((p/"blueprint.json").read_text(encoding="utf8"))
    engine.verify_bundle(blueprint)
    if engine.sha(spec)!=blueprint.get("spec_sha256"):
        raise ValueError("spec modified after blueprint compilation")
    if spec.get("project_id")!=project_id:raise ValueError("project ID mismatch")
    instance=active.get("task_instance_id","")
    if not isinstance(instance,str) or len(instance)!=32 or any(c not in "0123456789abcdef" for c in instance):
        raise ValueError("task instance nonce missing")
    task_sha=hashlib.sha256((active["task"]+"\n"+instance).encode("utf8")).hexdigest()
    if spec.get("task_sha256")!=task_sha:
        raise ValueError("blueprint does not belong to current task")
    holds=engine.validate(spec)
    if holds:raise ValueError("blueprint has unverified evidence: "+", ".join(holds))
    measured=spec.get("measurement_proof")
    if not isinstance(measured,dict) or not measured.get("method"):
        raise ValueError("calibration method and measurement proof missing")
    _verified_local_evidence(p,measured,"physical scale measurement")
    for ref in spec["references"]:
        if ref.get("verified") is True:
            _verified_local_evidence(p,ref,"view "+ref.get("view","unknown"))
    approval=p/"review_approval.json"
    if not approval.is_file() or approval.is_symlink():
        raise ValueError("independent user review receipt is missing")
    data=json.loads(approval.read_text(encoding="utf8"))
    if (data.get("schema")!="mwbs.blueprint.review.v1"
        or data.get("project_id")!=project_id
        or data.get("task_sha256")!=task_sha
        or data.get("bundle_sha256")!=blueprint["bundle_sha256"]
        or data.get("decision")!="APPROVED"
        or data.get("source")!="explicit_user_approval"):
        raise ValueError("blueprint review identity/hashes/approval invalid")
    return {"project_id":project_id,"bundle_sha256":blueprint["bundle_sha256"],
            "task_sha256":task_sha,"references":len(spec["references"])}
if __name__=="__main__":
    try:
        result=inspect()
        print("MWBS_BLUEPRINT_REVIEW_PASS",json.dumps(result,sort_keys=True))
    except Exception as exc:
        print("MWBS_BLUEPRINT_REVIEW_HOLD",type(exc).__name__,str(exc))
        sys.exit(5)
