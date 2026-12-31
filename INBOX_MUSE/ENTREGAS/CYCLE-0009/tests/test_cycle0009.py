#!/usr/bin/env python3
"""CYCLE-0009 regression/negative tests. Run: python3 tests/test_cycle0009.py metrics/cycle0009-metrics-run1.json metrics/cycle0009-metrics-run2.json metrics/gate-d-receipt.json"""
import json,sys
def load(p): return json.load(open(p))
def main():
    r1,r2,gd=[load(p) for p in sys.argv[1:4]]; n=0; ok=0
    def check(name,cond):
        nonlocal n,ok; n+=1; ok+=bool(cond); print(('PASS' if cond else 'FAIL'),name)
    check('original preserved',r1['original_preserved_final'] and r2['original_preserved_final'])
    check('cycle0007 preserved',r1['cycle0007_preserved_final'] and r2['cycle0007_preserved_final'])
    check('cycle0008 preserved + sha receipt',r1['cycle0008_preserved_final'] and r1['cycle0008_copy_sha256_before']=='e01131283360f3aa48bdbc76ba2691d02eeba76f34f6fd29daf3376aef55addc')
    check('copy identical as copied',r1['copy_identical_to_cycle0008_as_copied'])
    check('body+guide intact',r1['corpo_e_guia_intactos'] and r2['corpo_e_guia_intactos'])
    sw=r1['gate_b_skin_film']['sweep_offset_normal']
    check('sweep 5 offsets',sorted(sw,key=float)==['0.0','0.5','1.0','2.0','3.0'])
    check('sweep 5 poses each',all(len(v['poses'])==5 for v in sw.values()))
    check('gate B status consistent',r1['gate_b_skin_film']['status']==('PASS' if r1['gate_b_skin_film']['candidato_selecionado_mm'] is not None else 'HOLD'))
    check('baseline worst -1.027 reproduced',abs(r1['gate_c_fitting']['baseline_protegidos']['pior_min_mm']+1.027)<0.01)
    check('2 candidates measured',len(r1['gate_c_fitting']['candidatos'])==2)
    check('8 poses depois',len(r1['depois']['poses'])==8)
    check('fitting HOLD unless all strict gates',r1['fitting_status']==('APROVADO' if all(r1['gates_depois']['criterios'].values()) else 'HOLD'))
    check('gate D receipt PASS/HOLD consistent',gd['status'] in ('PASS','HOLD') and gd['copiados']['arquivos']==3002)
    check('gate D denylist empty',gd['denylist_violacoes']==[] and gd['assets_fora_shader']==[])
    check('gate D smoke all exit0',all(s['exit']==0 for s in gd['smoke_tests']))
    # reproducibility run1 vs run2 key metrics
    def key(r): return (r['gate_b_skin_film']['status'],r['gate_c_fitting']['baseline_protegidos'],r['gate_c_fitting']['vencedor'],r['fitting_status'],r['resumo_antes_depois'])
    check('REPRODUCIBLE key metrics run1==run2',key(r1)==key(r2))
    print(f'{ok}/{n} PASS'); 
    if ok==n: print('REPRODUCIBLE_OK')
    return 0 if ok==n else 1
if __name__=='__main__': sys.exit(main())
