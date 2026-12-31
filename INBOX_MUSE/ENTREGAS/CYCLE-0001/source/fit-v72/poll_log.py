#!/usr/bin/env python3
import sys, os, time
sys.path.insert(0, os.path.expanduser('~/workspace/motion-graphics/treinamento-3d/personagem-02-homem'))
import bridge
script = sys.argv[1]
path = f'MWBS-VIDEO-STUDIO/01_PROJETOS/TREINAMENTO_3D_RODADA_01/blueprint-fit-v72/run-{script}.log'
deadline = time.time() + int(sys.argv[2]) if len(sys.argv) > 2 else time.time() + 1200
last = ''
while time.time() < deadline:
    txt, err = bridge.call('read_text_file', {'file': path})
    if txt:
        last = txt
        if any(k in txt for k in ('FIT_BUILD_OK','FIT_VALIDATE_OK','PROBE_OK','CANDIDATE_OK', 'Traceback', 'Blender quit')):
            print(txt[-9000:]); raise SystemExit(0 if 'Traceback' not in txt else 1)
    time.sleep(15)
print('TIMEOUT polling; ultimo log:'); print(last[-9000:]); raise SystemExit(2)
