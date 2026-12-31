"""CYCLE-0003 automated tests (pure python, no bpy).
Run: python3 tests/test_cycle0003.py [metrics-run1.json metrics-run2.json]
Covers audit items 3-8 definitions; JSON/modifier divergence MUST fail.
"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'source', 'scanner'))
sys.path.insert(0, os.path.join(HERE, '..', 'source', 'garment-forge-validation'))
from anatomical_proximity import (  # noqa: E402
    assert_modifier_matches_json, classify_boundary_loops_v2, classify_sign,
    clearance_from_signed, ray_parity_inside, solidify_effective, summarize)
from fitting_validation import region_offsets, validate_fitting  # noqa: E402


def test_thickness_offset_from_modifier():
    # empirical Mixar: offset -1 inward, 0 centred, +1 outward
    assert solidify_effective(0.0035, 0.0)['inner_displacement_mm'] == -1.75
    assert solidify_effective(0.004, -1.0)['inner_displacement_mm'] == -4.0
    assert solidify_effective(0.004, 1.0)['inner_displacement_mm'] == 0.0
    assert solidify_effective(0.004, 1.0)['outer_displacement_mm'] == 4.0
    # 3.5 -> 4.0 mm at offset 0 shifts inner clearance by exactly -0.25
    assert clearance_from_signed(10, 4.0, 0) - clearance_from_signed(10, 3.5, 0) == -0.25


def test_json_modifier_divergence_fails():
    piece = {'solidify_efetivo': solidify_effective(0.0035, 0.0),
             'espessura_tecido_mm': 3.5}
    assert_modifier_matches_json(piece, 0.0035, 0.0)  # matches: ok
    for bad_t, bad_o in ((0.004, 0.0), (0.0035, 0.5)):  # live-copy 4.0mm case
        try:
            assert_modifier_matches_json(piece, bad_t, bad_o)
        except ValueError:
            pass
        else:
            raise AssertionError('divergence JSON/modifier must FAIL')


def test_robust_sign_unknown():
    assert classify_sign(20, 0.9, 50, False)[0] == 'OUTSIDE'
    assert classify_sign(20, -0.9, 50, True)[0] == 'INSIDE'
    assert classify_sign(20, 0.9, 3, False)[0] == 'UNKNOWN'      # near boundary
    assert classify_sign(20, 0.05, 50, False)[0] == 'UNKNOWN'     # tangent
    assert classify_sign(20, 0.9, 50, True)[0] == 'UNKNOWN'       # parity disagrees
    assert ray_parity_inside([1, 3, 1, 2, 1, 0]) is True
    assert ray_parity_inside([0, 2, 0, 4, 0, 2]) is False
    assert ray_parity_inside([1, 0]) is None


def _loops(scale=1.0):
    raw = [
        ('gola', [0, 0, 1.54], [0.16, 0.14, 0.04], [0, 0, 1], 48),
        ('punho_L', [0.62, -0.02, 1.23], [0.09, 0.09, 0.07], [0.9, -0.2, -0.4], 20),
        ('punho_R', [-0.62, -0.02, 1.23], [0.09, 0.09, 0.07], [-0.9, -0.2, -0.4], 20),
        ('barra', [0, 0, 1.02], [0.38, 0.24, 0.03], [0, 0, 1], 48),
    ]
    return [{'edges': e, 'centroid': [c * scale for c in cen],
             'bbox_size_m': [s * scale for s in size], 'normal': n}
            for _n, cen, size, n, e in raw]


def _landmarks(scale=1.0):
    lm = {
        'gola': {'position': [0, 0.01, 1.54], 'normal': [0, 0, 1],
                 'expected_diagonal_m': 0.21},
        'punho_L': {'position': [0.62, -0.02, 1.23], 'normal': [0.9, -0.2, -0.4],
                    'expected_diagonal_m': 0.12},
        'punho_R': {'position': [-0.62, -0.02, 1.23], 'normal': [-0.9, -0.2, -0.4],
                    'expected_diagonal_m': 0.12},
        'barra_sueter': {'position': [0, 0, 1.02], 'normal': [0, 0, 1],
                         'expected_diagonal_m': 0.44},
    }
    for v in lm.values():
        v['position'] = [c * scale for c in v['position']]
        v['expected_diagonal_m'] *= scale
    return lm


def test_loop_matching_normalized_and_scale_invariant():
    for scale in (1.0, 2.0, 0.5):
        labelled, missing = classify_boundary_loops_v2(
            _loops(scale), _landmarks(scale),
            [-0.8 * scale, -0.21 * scale, 0], [1.6 * scale, 0.32 * scale, 1.83 * scale],
            1.83 * scale)
        assert missing == [], (scale, missing)
        assert all(l['intencional'] for l in labelled), (scale, labelled)
        assert {l['classificacao'] for l in labelled} == {
            'gola', 'punho_L', 'punho_R', 'barra_sueter'}


def test_loop_extra_and_ambiguous_unknown():
    loops = _loops() + [
        # extra loop right next to the valid barra: one-to-one leaves it out
        {'edges': 48, 'centroid': [0.01, 0, 1.03],
         'bbox_size_m': [0.38, 0.24, 0.03], 'normal': [0, 0, 1]},
        # far accidental loop
        {'edges': 4, 'centroid': [0.1, 0, 1.30],
         'bbox_size_m': [0.02, 0.02, 0.02], 'normal': [0, 1, 0]},
    ]
    labelled, _missing = classify_boundary_loops_v2(
        loops, _landmarks(), [-0.8, -0.21, 0], [1.6, 0.32, 1.83], 1.83)
    intentional = [l for l in labelled if l['intencional']]
    unknown = [l for l in labelled if not l['intencional']]
    assert len(intentional) == 4, labelled
    assert len(unknown) == 2
    assert all(l['classificacao'] == 'UNKNOWN' for l in unknown)
    assert all(l['status'].startswith('REVIEW_REQUIRED') for l in unknown)


def test_fitting_offsets_and_hold():
    off = region_offsets(3.5, 0.0)
    assert off['peito']['offset_superficie_base_mm'] == 19 + 1.75
    off_out = region_offsets(4.0, 1.0)
    assert off_out['peito']['offset_superficie_base_mm'] == 19.0
    ok = validate_fitting({'peito': [18.0, 19.0, 20.0]}, 3.5, 0.0)
    assert ok['veredito_global'] == 'PASS' and ok['fitting_aprovado'] is False
    bad = validate_fitting({'peito': [-0.5, 19.0]}, 3.5, 0.0)
    assert bad['veredito_global'] == 'HOLD'
    unk = validate_fitting({'peito': [19.0]}, 3.5, 0.0, {'peito': 3})
    assert unk['regioes']['peito']['sinal_unknown'] == 3


def test_summary_and_topology_language():
    s = summarize([10.0, 20.0, 30.0], band=(5, 20, 35))
    assert s['mediana_mm'] == 20.0 and s['intersecoes_vertices'] == 0


def compare_reproducible(path_a, path_b):
    a, b = json.load(open(path_a)), json.load(open(path_b))
    for d in (a, b):
        d.pop('run_id', None)
        d.pop('test_copy_sha256_saved', None)
        for r in d.get('renders', {}).values():
            r.pop('sha256', None)
            r.pop('bytes', None)
    assert a == b, 'metrics JSON not reproducible for same file/poses'
    # divergence guard against the delivered JSON itself
    for name, piece in a['pecas'].items():
        eff = piece['solidify_efetivo']
        assert_modifier_matches_json(piece, eff['thickness_mm'] / 1000.0,
                                     eff['offset'])
    print('REPRODUCIBLE_OK', path_a, path_b)


if __name__ == '__main__':
    test_thickness_offset_from_modifier()
    test_json_modifier_divergence_fails()
    test_robust_sign_unknown()
    test_loop_matching_normalized_and_scale_invariant()
    test_loop_extra_and_ambiguous_unknown()
    test_fitting_offsets_and_hold()
    test_summary_and_topology_language()
    print('CYCLE0003_TESTS_OK 7/7')
    if len(sys.argv) == 3:
        compare_reproducible(sys.argv[1], sys.argv[2])
