"""Pure-math tests for Smart Cut pattern primitives (order B6.5.6).
Run: python3 -m pytest test_smart_cut_pattern_math.py -q
or:  python3 test_smart_cut_pattern_math.py
"""
import math, pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent/'source'/'smart-cut'))
from smart_cut_pattern_math import (loop_length, polygon_area, resample_loop,
    seam_pair_report, distribute_ease, flattening_distortion, offset_polygon,
    notch_positions, grain_check, marker_efficiency)

SQUARE = [(0,0),(0.4,0),(0.4,0.5),(0,0.5)]          # CCW
SQUARE_CW = SQUARE[::-1]

def test_loop_length_and_area():
    assert abs(loop_length(SQUARE)-1.8) < 1e-9
    assert abs(polygon_area(SQUARE)-0.2) < 1e-9

def test_resample_uniform():
    pts = resample_loop(SQUARE, 18)
    assert len(pts) == 18
    assert abs(loop_length(pts)-1.8) < 0.02  # corners cut slightly

def test_seam_pair_pass_opposite_winding():
    r = seam_pair_report(SQUARE, SQUARE_CW)
    assert r['status'] == 'PASS' and r['opposite_winding_as_expected_for_mating']

def test_seam_pair_rejects_large_mismatch():
    big = [(x*1.2, y*1.2) for x, y in SQUARE_CW]
    assert seam_pair_report(SQUARE, big)['status'] == 'FAIL'

def test_seam_pair_ease_band_is_hold_not_pass():
    slightly = [(x*1.035, y*1.035) for x, y in SQUARE_CW]
    assert seam_pair_report(SQUARE, slightly)['status'] == 'HOLD_EASE_REQUIRED'

def test_distribute_ease_mean_and_ends():
    f = distribute_ease(10, 0.03)
    assert abs(sum(f)/len(f) - 1.03) < 1e-9
    assert f[0] < f[5]  # more ease mid-seam

def test_flattening_flat_panel_passes():
    f3 = [((0,0,0),(0.4,0,0),(0.4,0.5,0)), ((0,0,0),(0.4,0.5,0),(0,0.5,0))]
    f2 = [((0,0),(0.4,0),(0.4,0.5)), ((0,0),(0.4,0.5),(0,0.5))]
    r = flattening_distortion(f3, f2)
    assert r['status'] == 'PASS' and abs(r['area_ratio']-1) < 1e-9

def test_flattening_curved_panel_holds():
    # hemisphere-ish patch flattened naively: large edge error -> HOLD
    f3 = [((0,0,0.2),(0.3,0,0),(0,0.3,0))]
    f2 = [((0,0),(0.3,0),(0,0.3))]
    r = flattening_distortion(f3, f2, fabric_stretch_ratio=0.02)
    assert r['status'] == 'HOLD_NOT_DEVELOPABLE'

def test_offset_polygon_expands_by_allowance():
    cut = offset_polygon(SQUARE, 0.01)  # 10 mm seam allowance
    assert abs(polygon_area(cut) - 0.42*0.52) < 1e-6
    assert abs(loop_length(cut) - (1.8 + 8*0.01)) < 1e-6

def test_notch_positions_arc_fractions():
    n = notch_positions(SQUARE, [0.0, 0.5])
    assert n[0]['point'] == (0.0, 0.0)
    assert abs(n[1]['arc_position_m'] - 0.9) < 1e-9

def test_grain_check():
    assert grain_check(2, 0)['status'] == 'PASS'
    assert grain_check(30, 0)['status'] == 'FAIL_GRAIN'
    assert grain_check(46, 0, allow_bias=True)['status'] == 'PASS'
    assert grain_check(178, 0)['status'] == 'PASS'  # grain has no direction

def test_marker_efficiency_and_grain_rotation_rule():
    pieces = [('front',0.45,0.7),('back',0.45,0.7),('sleeve',0.35,0.25)]
    r = marker_efficiency(pieces, 1.5)
    assert r['status'] == 'PASS' and 0 < r['efficiency_ratio'] < 1
    wide = [('panel',1.6,0.5)]
    assert marker_efficiency(wide, 1.5)['status'] == 'FAIL_PIECE_WIDER_THAN_FABRIC'
    assert marker_efficiency(wide, 1.5, allow_rotation_90=True)['status'] == 'PASS'

def test_deterministic():
    pieces = [('a',0.4,0.6),('b',0.4,0.6),('c',0.3,0.3)]
    assert marker_efficiency(pieces,1.4) == marker_efficiency(pieces,1.4)
    assert resample_loop(SQUARE,12) == resample_loop(SQUARE,12)

if __name__ == '__main__':
    fns = [v for k,v in sorted(globals().items()) if k.startswith('test_')]
    for fn in fns:
        fn(); print('PASS', fn.__name__)
    print(f'{len(fns)}/{len(fns)} PASS')
