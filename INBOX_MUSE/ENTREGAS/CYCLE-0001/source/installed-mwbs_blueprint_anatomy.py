bl_info = {
    "name": "MWBS Blueprint Anatomy | MB-Lab",
    "author": "MWBS",
    "version": (1, 0, 0),
    "blender": (4, 2, 0),
    "location": "View3D > Sidebar > MWBS Brain",
    "description": "Auditoria e ajuste anatomico MB-Lab em staging com QA e HOLD",
    "category": "3D View",
}

import bpy
import importlib.util
from pathlib import Path

_ROOT = Path.home() / "REA-GAME" / "TheForest_Unity6_MCP" / "BR_Brain" / "BLUEPRINT_ENGINE"
_LOADED = []
_OWNED_PROPS = []
_TARGET_CLASSES = (
    "MWBS_BP_OT_anatomy_audit",
    "MWBS_BP_OT_anatomy_fit_staging",
    "MWBS_BP_PT_anatomy",
)
_TARGET_PROPERTIES = (
    ("mwbs_bp_waist_cm", "Cintura alvo em cm"),
    ("mwbs_bp_chest_cm", "Torax alvo em cm"),
    ("mwbs_bp_shoulders_cm", "Ombros alvo em cm"),
)


def _module():
    source = _ROOT / "blender_panel.py"
    if not source.is_file():
        raise FileNotFoundError("Blueprint Engine nao encontrada: " + str(source))
    spec = importlib.util.spec_from_file_location("mwbs_blueprint_anatomy_panel_source", str(source))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def register():
    if _LOADED:
        return
    module = _module()
    for key, title in _TARGET_PROPERTIES:
        if not hasattr(bpy.types.Scene, key):
            setattr(bpy.types.Scene, key, bpy.props.FloatProperty(
                name=title, default=0.0, min=0.0, max=250.0, precision=3
            ))
            _OWNED_PROPS.append(key)
    try:
        for name in _TARGET_CLASSES:
            cls = getattr(module, name)
            if name == "MWBS_BP_PT_anatomy":
                # Register as a standalone section in MWBS Brain: avoids relying on
                # a separate panel add-on load order, while using the same engine.
                cls.bl_parent_id = ""
            if getattr(bpy.types, name, None) is not None:
                print("MWBS Anatomy already registered:", name)
                continue
            bpy.utils.register_class(cls)
            _LOADED.append(cls)
        print("MWBS_ANATOMY_ADDON_READY", [c.__name__ for c in _LOADED])
    except Exception:
        unregister()
        raise


def unregister():
    for cls in reversed(_LOADED):
        try:
            bpy.utils.unregister_class(cls)
        except Exception as ex:
            print("MWBS Anatomy unregister warning:", cls.__name__, ex)
    _LOADED.clear()
    for key in reversed(_OWNED_PROPS):
        if hasattr(bpy.types.Scene, key):
            delattr(bpy.types.Scene, key)
    _OWNED_PROPS.clear()
