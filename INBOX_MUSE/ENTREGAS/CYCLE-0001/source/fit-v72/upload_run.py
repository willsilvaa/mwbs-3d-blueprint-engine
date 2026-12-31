#!/usr/bin/env python3
"""Sobe script bpy + runner ao PC e executa Mixar headless via Bridge."""
import sys, os
sys.path.insert(0, os.path.expanduser('~/workspace/motion-graphics/treinamento-3d/personagem-02-homem'))
import bridge
PC_DIR = 'MWBS-VIDEO-STUDIO/01_PROJETOS/TREINAMENTO_3D_RODADA_01'
RUNNER = """const {spawn}=require('child_process');const fs=require('fs');
const exe='<PC_HOME>/AppData/Local/Programs/Mixar450/mixar.exe';
const script='__SCRIPT__';
fs.mkdirSync('blueprint-fit-v72',{recursive:true});const out=fs.openSync('blueprint-fit-v72/run-'+script+'.log','w');
const child=spawn(exe,['-b','--python',script],{detached:true,stdio:['ignore',out,out]});
child.unref();
console.log('DETACHED pid',child.pid,'script',script);
"""
def run(local_script, timeout=900):
    common = os.path.join(os.path.dirname(local_script), 'fit_v72_common.py')
    if os.path.exists(common):
        txt, err = bridge.call('write_text_file', {'file': f'{PC_DIR}/fit_v72_common.py',
                                                   'content': open(common).read(), 'overwrite': True})
        print('upload common', (txt or err)[:200])
    name = os.path.basename(local_script)
    code = open(local_script).read()
    txt, err = bridge.call('write_text_file', {'file': f'{PC_DIR}/{name}', 'content': code, 'overwrite': True})
    print('upload', name, (txt or err)[:300])
    txt, err = bridge.call('write_text_file', {'file': f'{PC_DIR}/fit_v72_runner.cjs', 'content': RUNNER.replace('__SCRIPT__', name), 'overwrite': True})
    print('upload runner', (txt or err)[:300])
    txt, err = bridge.call('terminal_execute', {'program': 'node', 'operation': 'run',
                                                'directory': PC_DIR, 'args': ['fit_v72_runner.cjs']}, timeout=timeout)
    print(txt or '')
    if err:
        print('ERR', err); raise SystemExit(1)
    return txt
if __name__ == '__main__':
    run(sys.argv[1], timeout=int(sys.argv[2]) if len(sys.argv) > 2 else 900)
