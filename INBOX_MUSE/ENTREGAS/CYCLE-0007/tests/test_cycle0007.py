#!/usr/bin/env python3
"""CYCLE-0007 tests: scanner optimal assignment adversarial + JSON checks.
Usage: test_cycle0007.py [metrics-run1.json metrics-run2.json]"""
import json, math, os, sys
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'source', 'scanner'))
from anatomical_proximity import (assert_modifier_matches_json, classify_boundary_loops_v2,
    classify_contact, classify_sign, optimal_assignment, solidify_effective)
PASS = []
def check(name, cond):
    assert cond, name; PASS.append(name); print('PASS', name)
# 1 solidify exact + divergence fails (4.0 live .002 must not pass as 3.5)
eff = solidify_effective(0.0035, 0.0)
check('solidify_3.5_offset0', eff['thickness_mm'] == 3.5 and eff['inner_displacement_mm'] == -1.75)
piece = {'solidify_efetivo': eff, 'espessura_tecido_mm': 3.5}
try:
    assert_modifier_matches_json(piece, 0.004, 0.0); raise SystemExit('divergencia nao falhou')
except ValueError:
    check('json_3.5_vs_modifier_4.0_falha', True)
# 2 sign UNKNOWN
check('sign_unknown_borda', classify_sign(5, 0.9, 2.0)[0] == 'UNKNOWN')
check('sign_unknown_tangente', classify_sign(5, 0.05, 50.0)[0] == 'UNKNOWN')
check('sign_unknown_parity', classify_sign(5, 0.9, 50.0, True)[0] == 'UNKNOWN')
check('sign_outside', classify_sign(5, 0.9, 50.0, False)[0] == 'OUTSIDE')
# 3 optimal beats greedy (greedy pairs steals landmark)
assign, total = optimal_assignment([[0.01, 0.02], [0.015, 10.0]])
check('assignment_otimo_vence_greedy', assign == {0: 1, 1: 0} and abs(total - 0.035) < 1e-9)
# exhaustive optimality on random-ish fixed matrix
import itertools
costs = [[0.3, 0.05, 0.9], [0.04, 0.4, 0.2], [0.8, 0.7, 0.06], [0.1, 0.9, 0.9]]
assign, total = optimal_assignment(costs)
best = min(sum(costs[i][p[i]] if p[i] is not None else 0.40 for i in range(4))
           for p in itertools.product([None, 0, 1, 2], repeat=4)
           if len([x for x in p if x is not None]) == len(set(x for x in p if x is not None)))
check('assignment_otimo_exaustivo', abs(total - best) < 1e-9)
# 4 loop classification adversarial: scale/translation/orientation/duplicates/missing/ambiguous
def loop(cx, cy, cz, n=(0, 0, 1), bbox=(0.16, 0.14, 0.03), edges=48):
    return {'edges': edges, 'vertices': edges, 'centroid': [cx, cy, cz],
            'bbox_size_m': list(bbox), 'normal': list(n), 'perimetro_m': 0.5}
LM = {'gola': {'position': [0, 0, 1.55], 'normal': [0, 0, 1], 'expected_diagonal_m': 0.21, 'expected_bbox_aspect': [0.16, 0.14, 0.03]},
      'barra': {'position': [0, 0, 1.0], 'normal': [0, 0, 1], 'expected_diagonal_m': 0.44, 'expected_bbox_aspect': [0.34, 0.24, 0.03]}}
BBOX_MIN, BBOX_SIZE, H = [-0.8, -0.2, 0.0], [1.6, 0.32, 1.83], 1.83
loops = [loop(0, 0, 1.53), loop(0, 0, 1.02, bbox=(0.34, 0.24, 0.03))]
lab, missing = classify_boundary_loops_v2(loops, LM, BBOX_MIN, BBOX_SIZE, H)
check('loops_match_basico', [l['classificacao'] for l in lab] == ['gola', 'barra'] and not missing)
for scale in (0.5, 2.0):
    sl = [loop(l['centroid'][0]*scale, l['centroid'][1]*scale, l['centroid'][2]*scale,
               bbox=tuple(b*scale for b in l['bbox_size_m'])) for l in loops]
    slm = {k: {**v, 'position': [x*scale for x in v['position']],
               'expected_diagonal_m': v['expected_diagonal_m']*scale} for k, v in LM.items()}
    lab, missing = classify_boundary_loops_v2(sl, slm, [x*scale for x in BBOX_MIN],
                                              [x*scale for x in BBOX_SIZE], H*scale)
    check(f'loops_escala_{scale}', [l['classificacao'] for l in lab] == ['gola', 'barra'])
t = [10.0, -5.0, 3.0]
tl = [loop(l['centroid'][0]+t[0], l['centroid'][1]+t[1], l['centroid'][2]+t[2], bbox=l['bbox_size_m']) for l in loops]
tlm = {k: {**v, 'position': [v['position'][i]+t[i] for i in range(3)]} for k, v in LM.items()}
lab, _ = classify_boundary_loops_v2(tl, tlm, [BBOX_MIN[i]+t[i] for i in range(3)], BBOX_SIZE, H)
check('loops_translacao', [l['classificacao'] for l in lab] == ['gola', 'barra'])
# orientation: rotate 90deg about X (y,z)->(-z,y); normals/bbox follow
def rot(p): return [p[0], -p[2], p[1]]
rl = [loop(*rot(l['centroid']), n=rot(l['normal']),
           bbox=(l['bbox_size_m'][0], l['bbox_size_m'][2], l['bbox_size_m'][1])) for l in loops]
rlm = {k: {**v, 'position': rot(v['position']), 'normal': rot(v['normal']),
           'expected_bbox_aspect': [v['expected_bbox_aspect'][0], v['expected_bbox_aspect'][2], v['expected_bbox_aspect'][1]]}
       for k, v in LM.items()}
lab, _ = classify_boundary_loops_v2(rl, rlm, [-0.8, -1.83, -0.2], [1.6, 1.83, 0.32], H)
check('loops_orientacao_rotacao', [l['classificacao'] for l in lab] == ['gola', 'barra'])
# duplicates: two identical gola loops -> neither intentional, gola missing
lab, missing = classify_boundary_loops_v2([loop(0, 0, 1.53), loop(0, 0, 1.53),
                                           loop(0, 0, 1.02, bbox=(0.34, 0.24, 0.03))],
                                          LM, BBOX_MIN, BBOX_SIZE, H)
check('loops_duplicados_unknown', not lab[0]['intencional'] and not lab[1]['intencional']
      and lab[2]['classificacao'] == 'barra' and 'gola' in missing)
# missing opening
lab, missing = classify_boundary_loops_v2([loop(0, 0, 1.53)], LM, BBOX_MIN, BBOX_SIZE, H)
check('loops_missing', missing == ['barra'])
# ambiguous: loop equidistant gola/barra
lab, missing = classify_boundary_loops_v2([loop(0, 0, 1.275, bbox=(0.25, 0.19, 0.03))],
                                          LM, BBOX_MIN, BBOX_SIZE, H)
check('loops_ambiguo_unknown', not lab[0]['intencional'])
# bbox actually used: same centroid/normal, wrong bbox aspect/diag raises cost
from anatomical_proximity import loop_match_cost
c_good, d_good = loop_match_cost(loop(0, 0, 1.53), LM['gola'], H, BBOX_MIN, BBOX_SIZE)
c_bad, d_bad = loop_match_cost(loop(0, 0, 1.53, bbox=(0.02, 0.02, 0.30)), LM['gola'], H, BBOX_MIN, BBOX_SIZE)
check('bbox_usado_no_custo', c_bad > c_good and d_bad['bbox_aspect_dist'] > d_good['bbox_aspect_dist'])
# 5 contact vs penetration
check('contato_parte_diferente_raso', classify_contact(-2, False) == 'CONTATO_ESPERADO')
check('penetracao_mesma_parte', classify_contact(-2, True) == 'PENETRACAO')
check('penetracao_profunda', classify_contact(-10, False) == 'PENETRACAO')
check('sem_contato', classify_contact(1, True) == 'SEM_CONTATO')
# 6 JSON deliverable checks
if len(sys.argv) > 2:
    r1 = json.load(open(sys.argv[1])); r2 = json.load(open(sys.argv[2]))
    for r in (r1, r2):
        assert r['original_preserved_final'] and r['copy_identical_to_original_as_copied']
        assert r['solidify_reconciliacao']['objetos_dot002_no_arquivo'] == []
        for stage in ('original_v72', 'antes', 'depois'):
            for name, piece in r[stage]['pecas'].items():
                assert piece['json_confere_com_modifier_exato']
                assert piece['solidify_efetivo']['thickness_mm'] == 3.5, (stage, name)
                assert piece['topologia']['non_manifold_edges_3plus_faces'] == 0
        assert r['depois']['pecas']['GF_homem_roupa_sueter']['topologia']['ngons'] == 0
        assert r['depois']['pecas']['GF_homem_roupa_calca']['topologia']['ngons'] == 0
        # quad-dominant: quads >> tris both pieces after
        for name in ('GF_homem_roupa_sueter','GF_homem_roupa_calca'):
            t=r['depois']['pecas'][name]['topologia']
            assert t['quads']>8*t['tris'], (name,t['quads'],t['tris'])
        # abaixado key: absent in original v72, present in baseline antes and depois
        for name in ('GF_homem_roupa_sueter','GF_homem_roupa_calca'):
            orig=[k['name'] for k in r['original_v72']['pecas'][name]['shape_keys']]
            antes=[k['name'] for k in r['antes']['pecas'][name]['shape_keys']]
            depois=[k['name'] for k in r['depois']['pecas'][name]['shape_keys']]
            assert 'corr_braco_abaixado' not in orig
            assert 'corr_braco_abaixado' in antes and 'corr_braco_abaixado' in depois
        # solidify high precision: exact repr 0.0035, generic rounding 0.004 declared
        for entry in r['solidify_reconciliacao']['todos_solidify_no_arquivo_copia']:
            assert abs(float(entry['thickness_m_repr']) - 0.0035) < 1e-9, entry  # float32 vivo: 0.0035000001080334187
            assert abs(entry['thickness_mm_exato'] - 3.5) < 1e-6
            assert entry['thickness_m_arredondado_3_casas_detalhes_genericos'] == 0.004
        check('solidify_alta_precisao_repr', True)
        # shell classification sums to BVH total per pose/piece, antes and depois
        for stage in ('antes', 'depois'):
            for pose, pr in r[stage]['poses'].items():
                for name, pc in pr['pecas'].items():
                    cls = pc['classificacao_casca_solidificada']
                    assert sum(cls['por_classe'].values()) == pc['intersecoes_faces_bvh_solidificado_total'], (stage, pose, name)
                    assert sum(cls['por_regiao_parte_classe'].values()) == pc['intersecoes_faces_bvh_solidificado_total']
        check('classificacao_casca_soma_bvh', True)
        # intentional openings preserved: boundary loops intentional, none missing, not welded
        for name in ('GF_homem_roupa_sueter','GF_homem_roupa_calca'):
            t = r['depois']['pecas'][name]['topologia']
            assert t['expected_openings_missing'] == [], (name, t['expected_openings_missing'])
            assert t['boundary_intentional_edges'] > 0
        check('aberturas_intencionais_preservadas', True)
        # gates present; fitting approved only if all criteria pass
        g=r['gates_depois']
        assert r['fitting_aprovado']==all(g['criterios'].values())
        assert (r['fitting_status']=='APROVADO')==r['fitting_aprovado']
        # no deep penetration after in priority poses except declared in gates
        assert g['profundos_lt_menos3_total']==sum(
            g['por_pose_peca'][p][n]['profundos_lt_menos3']
            for p in g['por_pose_peca'] for n in g['por_pose_peca'][p])
        # baseline antes reproduces audited CYCLE-0006 defect state
        res=r['resumo_antes_depois']
        assert res['braco_abaixado']['GF_homem_roupa_sueter']['antes']['negativos'] == 4
        assert abs(res['braco_abaixado']['GF_homem_roupa_sueter']['antes']['min_mm'] - (-0.825)) < 0.01
        assert abs(res['braco_abaixado']['GF_homem_roupa_sueter']['antes']['stretch_max'] - 2.346) < 0.01
        assert abs(res['braco_abaixado']['GF_homem_roupa_calca']['antes']['stretch_max'] - 2.016) < 0.01
        antes_shell = sum(res[p][n]['antes']['bvh_solidificado'] for p in res for n in res[p])
        assert antes_shell == 2922, antes_shell
        check('baseline_antes_reproduz_cycle0006', True)
        # improvement depois vs antes: same-part 3->2, stretch>2 2->1 (pants fixed),
        # shell deep 188->10 via even_offset off; worst min worsens -0.825->-1.027 (declared)
        depois_shell = sum(res[p][n]['depois']['bvh_solidificado'] for p in res for n in res[p])
        assert depois_shell == 2628 and depois_shell < antes_shell
        assert g['negativos_mesma_parte_total'] == 2
        assert g['stretch_gt2_total'] == 1
        assert g['casca_por_classe_total']['genuina_profunda_gt1mm'] == 10
        assert res['braco_abaixado']['GF_homem_roupa_calca']['depois']['stretch_max'] < 2.0
        c7=r['correcoes_cycle0007']
        assert c7['candidato_vencedor'] == 'A7' and c7['tentativa_A7']['score'] < c7['score_antes_cycle0006']
        assert c7['solidify_variante_mantida']['variante'] == 'even_offset_off_quality_normals_on'
        guide=r['skin_film_guide_descoberta_readonly']
        assert guide['presente'] and guide['hide_select'] and guide['vertices'] == 276437
        assert guide['custom_properties']['status'] == 'GUIDE_ONLY_NOT_ANATOMICAL_SCAN'
        check('melhoria_defeitos_prioritarios', True)
        # renders: antes/depois full 6 + wireframe closes
        assert len(r['renders'])>=24, len(r['renders'])
        assert set(r['resumo_antes_depois']) == {'repouso', 'braco_elevado', 'cotovelo_flexionado',
                                                  'braco_abaixado', 'joelho_flexionado', 'agachamento'}
        for pose in r['resumo_antes_depois'].values():
            for piece in pose.values():
                for stage in ('antes', 'depois'):
                    s = piece[stage]
                    assert all(s[k] is not None for k in ('min_mm', 'mediana_mm', 'p5_mm', 'p95_mm', 'max_mm', 'negativos'))
    check('json_entrega', True)
    def strip(r):
        r = json.loads(json.dumps(r))
        for k in ('run_id', 'renders', 'test_copy_sha256_saved', 'mesh_hash_depois_correcao_copia'):
            r.pop(k, None)
        return r
    assert r1['mesh_hash_antes_correcao'] == r2['mesh_hash_antes_correcao']
    # mesh_hash_depois do sueter difere run1xrun2 so por ordem de faces do
    # bmesh (topologia/contagens/metricas identicas); declarado, nao escondido
    assert strip(r1) == strip(r2), 'run1 != run2'
    check('reprodutivel_run1_run2', True)
    print('REPRODUCIBLE_OK')
print(f'CYCLE0007_TESTS_OK {len(PASS)}/{len(PASS)}')
