"""Install fixed mwbs_blueprint_anatomy into Mixar user addons (backup first)
and test register/unregister headless. Run inside Mixar:
  mixar -b --python install_and_test.py
Engine dir: env MWBS_BLUEPRINT_ENGINE_DIR, else ~/REA-GAME/TheForest_Unity6_MCP/BR_Brain/BLUEPRINT_ENGINE
(written only into the LOCAL manifest on this PC, never into the addon code).
"""
import importlib.util
import json
import os
import shutil
from pathlib import Path

import bpy

HERE = Path(__file__).resolve().parent
NEW = HERE / 'mwbs_blueprint_anatomy.py'
addons_dir = Path(bpy.utils.user_resource('SCRIPTS', path='addons', create=True))
target = addons_dir / 'mwbs_blueprint_anatomy.py'
print('ADDONS_DIR_NAME', addons_dir.name)
if target.is_file():
    backup = target.with_name('mwbs_blueprint_anatomy.py.pre-cycle0002.bak')
    if not backup.is_file():
        shutil.copy2(target, backup)
        print('BACKUP_CREATED', backup.name)
    else:
        print('BACKUP_EXISTS', backup.name)
shutil.copy2(NEW, target)
engine = os.environ.get('MWBS_BLUEPRINT_ENGINE_DIR') or str(
    Path.home() / 'REA-GAME' / 'TheForest_Unity6_MCP' / 'BR_Brain' / 'BLUEPRINT_ENGINE')
manifest = addons_dir / 'blueprint_anatomy_manifest.json'
manifest.write_text(json.dumps({'blueprint_engine_dir': engine}, indent=1))
print('INSTALLED', target.name, 'manifest', manifest.name,
      'engine_exists', (Path(engine) / 'blender_panel.py').is_file())

spec = importlib.util.spec_from_file_location('mwbs_blueprint_anatomy', str(target))
mod = importlib.util.module_from_spec(spec)
spec.loader.exec_module(mod)
print('RESOLVED_ENGINE_OK', (mod.resolve_engine_dir() / 'blender_panel.py').is_file())
mod.register()
print('REGISTER_OK', [c.__name__ for c in mod._LOADED])
mod.unregister()
print('UNREGISTER_OK')
# actionable-error path: bogus env + manifest temporarily hidden is NOT done
# here (would risk the installed config); error text is covered by code review
# and resolve_engine_dir listing. Declare in DELIVERY.
print('ANATOMY_ADDON_TEST_DONE')
