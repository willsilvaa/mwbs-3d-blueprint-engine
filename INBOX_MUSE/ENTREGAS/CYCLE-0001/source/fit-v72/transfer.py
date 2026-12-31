#!/usr/bin/env python3
"""Transfere imagens/json do PC (blueprint-fit-v72) via base64 pelo Bridge."""
import sys, os, base64
sys.path.insert(0, os.path.expanduser('~/workspace/motion-graphics/treinamento-3d/personagem-02-homem'))
import bridge
PC_DIR = 'MWBS-VIDEO-STUDIO/01_PROJETOS/TREINAMENTO_3D_RODADA_01'
LOCAL = os.path.expanduser('~/workspace/motion-graphics/blueprint-engine/fit-v72')
CONVERT = """const fs=require('fs');
const name=fs.readFileSync('blueprint-fit-v72/transfer-name.txt','utf8').trim();
const b=fs.readFileSync('blueprint-fit-v72/'+name);
fs.writeFileSync('blueprint-fit-v72/transfer.b64.txt',b.toString('base64'));
console.log(name,b.length);
"""
def fetch(name, subdir=''):
    bridge.call('write_text_file', {'file': f'{PC_DIR}/blueprint-fit-v72/transfer-name.txt',
                                    'content': name, 'overwrite': True})
    bridge.call('write_text_file', {'file': f'{PC_DIR}/fit_v72_transfer.cjs',
                                    'content': CONVERT, 'overwrite': True})
    txt, err = bridge.call('terminal_execute', {'program': 'node', 'operation': 'run',
                                                'directory': PC_DIR, 'args': ['fit_v72_transfer.cjs']})
    if err:
        print('transfer falhou', name, txt, err); return False
    txt, err = bridge.call('read_text_file', {'file': f'{PC_DIR}/blueprint-fit-v72/transfer.b64.txt'})
    if err or not txt:
        print('leitura falhou', name, err); return False
    raw = base64.b64decode(txt.strip())
    dest_dir = os.path.join(LOCAL, subdir)
    os.makedirs(dest_dir, exist_ok=True)
    dest = os.path.join(dest_dir, os.path.basename(name))
    open(dest, 'wb').write(raw)
    print('ok', dest, len(raw))
    return True
if __name__ == '__main__':
    subdir = sys.argv[1]
    for name in sys.argv[2:]:
        fetch(name, subdir)
