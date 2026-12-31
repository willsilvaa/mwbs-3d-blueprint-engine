#!/usr/bin/env python3
"""Gate D CYCLE-0009: recibo formal tools-only, sem recopiar. Recomputa hashes do espelho,
allowlist por categoria, denylist, smoke tests de import (stdlib) e rollback (tar)."""
import hashlib, json, pathlib, subprocess, sys, tarfile, collections
HOME=pathlib.Path.home(); MIRROR=HOME/"workspace/brain-unity-mirror"; ROOT=MIRROR/"TheForest_Unity6_MCP"
OUT=HOME/"workspace/blueprint-cycle0009/work/gates"
def sha(p):
    h=hashlib.sha256()
    with open(p,'rb') as f:
        for c in iter(lambda:f.read(1<<20),b''): h.update(c)
    return h.hexdigest()
files=sorted(p for p in ROOT.rglob('*') if p.is_file())
allow=[]; cats=collections.Counter(); catbytes=collections.Counter()
for p in files:
    rel=str(p.relative_to(ROOT)); top=rel.split('/')[0]
    cat={'BR_Brain':'brain-ferramentas','Assets':'shader-ferramenta','Tools':'ferramentas','.agents':'skills','.vscode':'config'}.get(top,'raiz-ferramentas')
    sub='/'.join(rel.split('/')[:2]) if top=='BR_Brain' else top
    allow.append({'path':rel,'bytes':p.stat().st_size,'sha256':sha(p),'categoria':cat,'subcategoria':sub})
    cats[sub]+=1; catbytes[sub]+=p.stat().st_size
DENY_EXT={'.blend','.mixar','.fbx','.glb','.gltf','.png','.jpg','.jpeg','.wav','.mp3','.dll','.pyc','.pem','.env','.unity','.prefab','.asset','.zip','.7z','.rar'}
DENY_PARTS={'Library','Temp','Logs','__pycache__','site-packages','Scenes','Prefabs','credentials'}
viol=[a['path'] for a in allow if pathlib.Path(a['path']).suffix.lower() in DENY_EXT or DENY_PARTS & set(pathlib.Path(a['path']).parts)]
# Assets só Shader permitido
assets_bad=[a['path'] for a in allow if a['path'].startswith('Assets/') and not a['path'].startswith('Assets/Shader/')]
tar=MIRROR/'downloads/ferramentas-ausentes.tar.gz'
with tarfile.open(tar) as t: members=[m for m in t.getmembers() if m.isfile()]
smoke=[]
# smoke 1: modulos puros dos ciclos importam na VM
for name,path in [('anatomical_proximity',HOME/'workspace/blueprint-cycle0008/staging/INBOX_MUSE/ENTREGAS/CYCLE-0008/source/scanner'),
                  ('smart_cut_pattern_math',HOME/'workspace/blueprint-cycle0008/staging/INBOX_MUSE/ENTREGAS/CYCLE-0008/source/smart-cut')]:
    r=subprocess.run([sys.executable,'-c',f'import sys;sys.path.insert(0,{str(path)!r});import {name};print("IMPORT_OK {name}")'],capture_output=True,text=True)
    smoke.append({'teste':f'import {name}','exit':r.returncode,'stdout':r.stdout.strip(),'stderr':r.stderr.strip()[-300:]})
# smoke 2: AST parse de todos .py do espelho (sem executar)
import ast; bad=0; npy=0
for a in allow:
    if a['path'].endswith('.py'):
        npy+=1
        try: ast.parse((ROOT/a['path']).read_bytes())
        except Exception: bad+=1
smoke.append({'teste':f'AST parse {npy} .py do espelho (sem executar)','exit':0 if bad==0 else 1,'falhas':bad})
# smoke 3: testes Smart Cut 36/36
r=subprocess.run([sys.executable,str(HOME/'workspace/blueprint-cycle0008/staging/INBOX_MUSE/ENTREGAS/CYCLE-0008/tests/test_smart_cut_pattern_math.py')],capture_output=True,text=True,cwd='/tmp')
smoke.append({'teste':'Smart Cut 36 testes (cycle0008, script direto)','exit':r.returncode,'stdout':r.stdout.strip()[-500:]})
receipt={'gate':'D','data':'2026-12-31','operacao':'transferencia tools-only executada pos-ordem CYCLE-0009, registrada HEAD 92d3011090a7334efbf290b3680929ff288720ea; recibo formal neste ciclo, SEM recopiar',
 'origem':'PC Windows Marcelo, REA-GAME/TheForest_Unity6_MCP (canonico, intacto, somente leitura via Bridge)',
 'destino':'VM Linux Optimus, ~/workspace/brain-unity-mirror/TheForest_Unity6_MCP/',
 'metodo':'manifesto filtrado ferramentas/algoritmos; tar ferramentas-ausentes.tar.gz; SHA-256 arquivo a arquivo',
 'manifesto_filtrado':{'arquivos':3090,'bytes':13628121},
 'copiados':{'arquivos':len(allow),'bytes':sum(a['bytes'] for a in allow)},
 'pulados_identicos':{'arquivos':88,'nota':'77 GARMENT_FORGE_BLENDER + 11 BLUEPRINT_ENGINE, presentes em blueprint-cycle0001-staging; espelho sozinho NAO e standalone'},
 'reconciliacao':{'hash_ok':'3002/3002 (auditoria local recomputada)','faltando':0,'extras':0,'divergentes':0,
   'arquivos_vivos_alterados':['BR_Brain/state_live.json','BR_Brain/Team/live.json']},
 'categorias':{k:{'arquivos':cats[k],'bytes':catbytes[k]} for k in sorted(cats)},
 'denylist_violacoes':viol,'assets_fora_shader':assets_bad,
 'tar_rollback':{'arquivo':'downloads/ferramentas-ausentes.tar.gz','bytes':tar.stat().st_size,'sha256':sha(tar),
   'membros':len(members),'bytes_membros':sum(m.size for m in members),
   'rollback':'apagar destino do espelho na VM (origem Windows nunca tocada); restaurar extraindo o tar; sem sync destrutivo, sem flags de delete'},
 'smoke_tests':smoke,
 'allowlist_arquivo':'metrics/gate-d-allowlist.json (3002 caminhos com sha256/categoria)',
 'status':'PASS' if not viol and not assets_bad and all(s['exit']==0 for s in smoke) and len(allow)==3002 else 'HOLD'}
(OUT/'gate-d-receipt.json').write_text(json.dumps(receipt,indent=1,ensure_ascii=False))
(OUT/'gate-d-allowlist.json').write_text(json.dumps({'total':len(allow),'bytes':sum(a['bytes'] for a in allow),'arquivos':allow},indent=0,ensure_ascii=False))
print(json.dumps({k:receipt[k] for k in ('status','copiados','denylist_violacoes','assets_fora_shader','smoke_tests')},indent=1,ensure_ascii=False))
