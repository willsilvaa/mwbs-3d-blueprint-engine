"""Automated metric-definition tests (pure python, no bpy needed).
Run: python3 tests/test_metric_definitions.py
Also validates reproducibility: two metrics JSONs from same file/pose must
be identical except run_id (pass two paths as argv to compare)."""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'source', 'scanner'))
sys.path.insert(0, os.path.join(HERE, '..', 'source', 'garment-forge-validation'))
from anatomical_proximity import (METRIC_DEFINITIONS, classify_boundary_loops,  # noqa: E402
                                  percentile, summarize)
from fitting_validation import region_offsets, validate_fitting  # noqa: E402


def test_percentile_and_summary():
    s = summarize([10.0, 20.0, 30.0, 40.0], band=(5, 25, 35))
    assert s['n'] == 4 and s['min_mm'] == 10.0 and s['max_mm'] == 40.0
    assert s['mediana_mm'] == 25.0, s
    assert percentile([0.0, 100.0], 5) == 5.0
    assert s['intersecoes_vertices'] == 0
    assert summarize([-1.0, 5.0])['intersecoes_vertices'] == 1


def test_definitions_disjoint_topology():
    d = METRIC_DEFINITIONS
    assert 'exactly 1' in d['boundary_edge']
    assert '3+' in d['non_manifold_edge']
    assert 'thickness' in d['inner_clearance_mm']


def test_boundary_classification():
    loops = [
        {'edges': 40, 'centroid': [0, 0, 1.58], 'bbox_size_m': [0.2, 0.2, 0.05]},
        {'edges': 30, 'centroid': [0.55, 0, 0.95], 'bbox_size_m': [0.1, 0.1, 0.1]},
        {'edges': 30, 'centroid': [-0.55, 0, 0.95], 'bbox_size_m': [0.1, 0.1, 0.1]},
        {'edges': 36, 'centroid': [0, 0, 1.02], 'bbox_size_m': [0.4, 0.25, 0.03]},
        {'edges': 4, 'centroid': [0.1, 0, 1.30], 'bbox_size_m': [0.02, 0.02, 0.02]},
    ]
    labelled, missing = classify_boundary_loops(loops, 'sueter')
    assert sum(l['edges'] for l in labelled if l['intencional']) == 136
    assert sum(l['edges'] for l in labelled if not l['intencional']) == 4
    assert missing == []


def test_fitting_validation_offsets_and_hold():
    off = region_offsets(4.0)
    assert off['peito']['offset_superficie_base_mm'] == 21.0  # 19 + 4/2
    ok = validate_fitting({'peito': [18.0, 19.0, 20.0]}, 4.0)
    assert ok['veredito_global'] == 'PASS'
    bad = validate_fitting({'peito': [-0.5, 19.0]}, 4.0)
    assert bad['veredito_global'] == 'HOLD'


def compare_reproducible(path_a, path_b):
    a = json.load(open(path_a))
    b = json.load(open(path_b))
    for d in (a, b):
        d.pop('run_id', None)
        d.pop('test_copy_sha256_saved_with_collection', None)
        for r in d.get('renders', {}).values():
            r.pop('sha256', None)
            r.pop('bytes', None)
    assert a == b, 'metrics JSON not reproducible for same file/pose'
    print('REPRODUCIBLE_OK', path_a, path_b)


if __name__ == '__main__':
    test_percentile_and_summary()
    test_definitions_disjoint_topology()
    test_boundary_classification()
    test_fitting_validation_offsets_and_hold()
    print('METRIC_DEFINITION_TESTS_OK 4/4')
    if len(sys.argv) == 3:
        compare_reproducible(sys.argv[1], sys.argv[2])
