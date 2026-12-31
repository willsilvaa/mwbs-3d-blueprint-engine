"""MB-Lab live morph fitting for MWBS Blueprint Engine — staging only.

Uses native MB-Lab RNA meta parameters (character_mass, character_tone)
and MB-Lab measurements in centimeters. Never edits mesh vertex arrays or
finalizes or exports a character. Always restores original parameters on
failure, preview-only runs, or if numerical QA is not passed.
"""
from __future__ import annotations
import math

SCHEMA="mwbs.mblab.livefit.v1"
ALLOWED_MEASURES={
    "body_height_Z", "shoulders_width", "waist_girth",
    "chest_girth", "neck_girth", "chest_width_X"
}


def _number(value, name, minimum=None, maximum=None):
    if isinstance(value, bool) or not isinstance(value,(int,float)):
        raise ValueError(name+" requires a finite numeric value")
    v=float(value)
    if not math.isfinite(v):
        raise ValueError(name+" must be finite")
    if minimum is not None and v<minimum: raise ValueError(name+" below minimum")
    if maximum is not None and v>maximum: raise ValueError(name+" above maximum")
    return v


def validate_scene(bpy, obj):
    scene=bpy.context.scene
    if not scene.name.startswith("MWBS_BLUEPRINT_ANATOMY_STAGING"):
        raise RuntimeError("Live fitting must run in named isolated STAGING scene")
    if obj is None or obj.type!="MESH" or obj.name not in scene.objects:
        raise RuntimeError("Select a mesh in active staging scene")
    if "MBLab" not in bpy.context.preferences.addons:
        raise RuntimeError("MBLab is not enabled")
    if obj.get("manuellab_id") is None:
        raise RuntimeError("Cannot prove MB-Lab provenance")
    if len([o for o in scene.objects if o.type=="MESH" and o.get("manuellab_id") is not None])!=1:
        raise RuntimeError("Pre-finalization MB-Lab supports one character per scene")
    for p in ("character_mass", "character_tone"):
        if not hasattr(obj,p):raise RuntimeError("MB-Lab meta parameter absent: "+p)
    return scene


def measure_m(obj, names):
    output={}
    for key in names:
        if key not in ALLOWED_MEASURES or not hasattr(obj,key):
            raise ValueError("Unknown MB-Lab measure: "+str(key))
        output[key]=_number(getattr(obj,key),key,0.0001)/100.0
    return output


def run_fit(bpy, obj, target_measurements_m, tolerance_m, *,
            rounds=7, search_span=.25, apply=False, reference_kind="synthetic"):
    """Returns fit report; only mutate staging when apply=True and fit passes.

    Real MB-Lab RNA callbacks are used; no direct mesh editing. This cannot
    establish resemblance to a person without calibrated reference images.
    """
    scene=validate_scene(bpy,obj)
    if not isinstance(target_measurements_m,dict) or not target_measurements_m:
        raise ValueError("Nonempty target measurements required")
    if len(target_measurements_m)>len(ALLOWED_MEASURES):
        raise ValueError("Too many metrics")
    target={k:_number(v,k+".target",.00001) for k,v in target_measurements_m.items()}
    tol={k:_number(tolerance_m[k],k+".tolerance",.000001,.1) for k in target}
    for k in target:
        if k not in ALLOWED_MEASURES: raise ValueError("Unsupported metric: "+k)
    if isinstance(rounds,bool) or not isinstance(rounds,int) or not 1<=rounds<=12:
        raise ValueError("rounds must be integer 1..12")
    span=_number(search_span,"search_span",0.000001,.5)
    old=(float(obj.character_mass),float(obj.character_tone))
    if abs(old[0])>1.0 or abs(old[1])>1.0:
        raise RuntimeError("MB-Lab parameters out of bounds")
    if apply and reference_kind=="synthetic":
        # Synthetic calibration can be explored in staging but never approved.
        pass
    best=tuple(old)
    count=0
    keep=False
    def evaluate(pair):
        obj.character_mass=float(pair[0])
        obj.character_tone=float(pair[1])
        values=measure_m(obj,target)
        score=sum(((values[k]-target[k])/tol[k])**2 for k in target)
        return values,score
    try:
        initial,score=evaluate(best)
        count+=1
        for level in range(rounds):
            step=span/(2**(level+1))
            for axis in (0,1):
                for direction in (-1,1):
                    candidate=list(best)
                    candidate[axis]=round(max(-1.0,min(1.0,
                                          candidate[axis]+direction*step)),8)
                    values,candidate_score=evaluate(candidate)
                    count+=1
                    if candidate_score+1e-10<score:
                        score=candidate_score
                        best=tuple(candidate)
        final,score=evaluate(best)
        count+=1
        maxerr=max(abs(final[k]-target[k]) for k in target)
        pass_numeric=all(abs(final[k]-target[k])<=tol[k] for k in target)
        result={
            "schema":SCHEMA,"model":obj.name,
            "source":"MBLab native RNA","reference_kind":reference_kind,
            "original_parameters":{"character_mass":old[0],"character_tone":old[1]},
            "suggested_parameters":{"character_mass":best[0],"character_tone":best[1]},
            "targets_m":target,"tolerances_m":tol,
            "observed_before_m":initial,"observed_suggestion_m":final,
            "metric_score":score,"max_error_m":maxerr,
            "numeric_qa":"PASS" if pass_numeric else "FAIL",
            "visual_qa":"NOT_TESTED",
            "deformation_qa":"NOT_TESTED",
            "production_gate":"HOLD","export_gate":"HOLD",
            "evaluations":count,"applied_to_staging":bool(apply and pass_numeric)
        }
        if apply and pass_numeric:
            scene["MWBS_ANATOMY_LIVE_FIT"]="METRIC_PASS_REFERENCE_"+reference_kind.upper()+"_EXPORT_HOLD"
            scene["MWBS_ANATOMY_MASS_TONE"]=list(best)
            scene["MWBS_ANATOMY_NUMERIC_MAX_ERROR_M"]=float(maxerr)
            scene["MWBS_ANATOMY_EXPORT"]="HOLD"
            keep=True
        return result
    finally:
        if not keep:
            obj.character_tone=old[1]
            obj.character_mass=old[0]
