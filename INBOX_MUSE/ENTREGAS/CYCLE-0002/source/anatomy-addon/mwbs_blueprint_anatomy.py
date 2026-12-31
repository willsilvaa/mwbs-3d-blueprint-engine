bl_info = {
    "name": "MWBS Blueprint Anatomy | MB-Lab",
    "author": "MWBS",
    "version": (1, 1, 0),
    "blender": (4, 2, 0),
    "location": "View3D > Sidebar > MWBS Brain",
    "description": "Auditoria e ajuste anatomico MB-Lab em staging com QA e HOLD",
    "category": "3D View",
}

"""CYCLE-0002: rigid absolute-path dependency removed.

Blueprint Engine location resolution order (first hit wins):
1. Environment variable MWBS_BLUEPRINT_ENGINE_DIR.
2. Manifest JSON next to this addon file: blueprint_anatomy_manifest.json
   with {"blueprint_engine_dir": "<path or path relative to manifest>"}.
3. Addon preference `blueprint_engine_dir` (Edit > Preferences > Add-ons).
4. Sibling folder `BLUEPRINT_ENGINE/` next to this addon file.
If none resolves to a folder containing blender_panel.py, register()
raises an actionable error listing every location tried and how to fix it.
No personal absolute path is hardcoded.
"""

import bpy
import importlib.util
import json
import os
from pathlib import Path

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


class MWBSBlueprintAnatomyPreferences(bpy.types.AddonPreferences):
    bl_idname = __name__
    blueprint_engine_dir: bpy.props.StringProperty(
        name="Blueprint Engine folder",
        description="Folder containing blender_panel.py (BLUEPRINT_ENGINE)",
        subtype='DIR_PATH', default="")

    def draw(self, context):
        self.layout.prop(self, "blueprint_engine_dir")
        self.layout.label(text="Or set MWBS_BLUEPRINT_ENGINE_DIR / blueprint_anatomy_manifest.json")


def _candidates():
    here = Path(__file__).resolve().parent
    tried = []
    env = os.environ.get("MWBS_BLUEPRINT_ENGINE_DIR", "").strip()
    if env:
        tried.append(("env MWBS_BLUEPRINT_ENGINE_DIR", Path(env).expanduser()))
    manifest = here / "blueprint_anatomy_manifest.json"
    if manifest.is_file():
        try:
            data = json.loads(manifest.read_text(encoding="utf-8"))
            raw = str(data.get("blueprint_engine_dir", "")).strip()
            if raw:
                p = Path(raw).expanduser()
                if not p.is_absolute():
                    p = here / p
                tried.append(("manifest blueprint_anatomy_manifest.json", p))
        except Exception as exc:  # manifest broken: report, keep fallbacks
            tried.append((f"manifest unreadable ({exc})", manifest))
    try:
        prefs = bpy.context.preferences.addons[__name__].preferences
        if prefs.blueprint_engine_dir.strip():
            tried.append(("addon preference", Path(bpy.path.abspath(prefs.blueprint_engine_dir))))
    except Exception:
        pass
    tried.append(("sibling BLUEPRINT_ENGINE/", here / "BLUEPRINT_ENGINE"))
    return tried


def resolve_engine_dir():
    tried = _candidates()
    for _source, path in tried:
        if (path / "blender_panel.py").is_file():
            return path
    listing = "\n".join(f"  - {src}: {path}" for src, path in tried)
    raise FileNotFoundError(
        "MWBS Blueprint Anatomy: BLUEPRINT_ENGINE not found (blender_panel.py missing).\n"
        f"Tried:\n{listing}\n"
        "Fix one of: set env MWBS_BLUEPRINT_ENGINE_DIR to the BLUEPRINT_ENGINE folder; "
        "create blueprint_anatomy_manifest.json next to this addon with "
        '{"blueprint_engine_dir": "<path>"}; set the folder in '
        "Edit > Preferences > Add-ons > MWBS Blueprint Anatomy; or place a "
        "BLUEPRINT_ENGINE/ folder next to this addon file.")


def _module():
    source = resolve_engine_dir() / "blender_panel.py"
    spec = importlib.util.spec_from_file_location("mwbs_blueprint_anatomy_panel_source", str(source))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def register():
    if _LOADED:
        return
    bpy.utils.register_class(MWBSBlueprintAnatomyPreferences)
    _LOADED.append(MWBSBlueprintAnatomyPreferences)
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
