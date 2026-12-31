"""CYCLE-0008 evidence tests: run1 x run2 metrics + gate invariants.
Run: python3 tests/test_cycle0008.py metrics/cycle0008-metrics-run1.json metrics/cycle0008-metrics-run2.json"""
import json, pathlib, sys
r1, r2 = (json.loads(pathlib.Path(p).read_text()) for p in sys.argv[1:3])
checks = []
def chk(name, cond):
    checks.append((name, bool(cond))); print('PASS' if cond else 'FAIL', name)

chk('original_preserved', r1['original_preserved_final'] and r2['original_preserved_final'])
chk('original_hash_known', r1['original_sha256_before'] == 'ed56f1f08cab2ae5b65d6dc12b95840e6a362cbdcedeb8abeb484fb98cf0548a')
chk('cycle0007_copy_preserved', r1['cycle0007_preserved_final'] and r2['cycle0007_preserved_final'])
chk('cycle0007_hash_known', r1['cycle0007_copy_sha256_before'] == '06cd4977b5b187b7b14bf572537a9cfef3db92b55dd8742cc99c415e2d8e89df')
chk('copy_identical_as_copied', r1['copy_identical_to_cycle0007_as_copied'])
chk('body_guide_intact', r1['corpo_e_guia_intactos'] and r2['corpo_e_guia_intactos'])
chk('baseline_restored_no_winner', r1['gate_c_fitting']['vencedor'] is None)
chk('garments_hash_restored', not any(r1['mesh_hash_mudou_na_copia'].values()))
chk('fitting_hold', r1['fitting_status'] == 'HOLD' and not r1['fitting_aprovado'])
chk('gate_b_hold', r1['gate_b_skin_film']['status'] == 'HOLD')
med = r1['gate_b_skin_film']['teste_mapeamento_copia_descartavel_armature']['resultados']['repouso']['signed_mm']['mediana']
chk('guide_mapped_median_near_zero', abs(med) < 0.5)
chk('guide_counts', r1['gate_b_skin_film']['guia']['vertices'] == 276437)
chk('zero_deep_pass', r1['gates_depois']['criterios']['zero_profundo'])
chk('same_part_not_zero', r1['gates_depois']['negativos_mesma_parte_total'] == 3)
chk('stretch_gt2_one', r1['gates_depois']['stretch_gt2_total'] == 1)
chk('candidates_rejected', all(not c['aceito'] for c in r1['gate_c_fitting']['candidatos'].values()))
chk('two_candidates', len(r1['gate_c_fitting']['candidatos']) == 2)
# reproducibility: identical except run_id and saved-copy hash
a, b = dict(r1), dict(r2)
for k in ('run_id', 'test_copy_sha256_saved'):
    a.pop(k, None); b.pop(k, None)
for d in (a, b):  # JPEG comment metadata differs per render; pixels/sizes equal
    for info in d.get('renders', {}).values(): info.pop('sha256', None)
chk('run1_run2_identical_except_run_id_saved_hash_render_jpeg_sha', a == b)
failed = [n for n, ok in checks if not ok]
print(f"{len(checks)-len(failed)}/{len(checks)} PASS" + (' REPRODUCIBLE_OK' if not failed else f' FAIL {failed}'))
sys.exit(1 if failed else 0)
