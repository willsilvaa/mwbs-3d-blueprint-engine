"""Smart Cut regression tests CYCLE-0008 Gate A (extends CYCLE-0007 13).
Run: python3 test_smart_cut_pattern_math.py  (or pytest -q)"""
import math, pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent/'source'/'smart-cut'))
from smart_cut_pattern_math import (
    SmartCutConfig, loop_length, polygon_area, signed_area, validate_loop,
    resample_loop, seam_pair_report, distribute_ease, distortion_evaluate,
    flattening_distortion, develop_panel, triangulate_panel_deterministic,
    offset_polygon, cut_line_report, notch_positions, notch_report,
    grain_check, marker_efficiency, marker_best_width, placements_collide)

SQUARE = [(0,0),(0.4,0),(0.4,0.5),(0,0.5)]      # CCW
SQUARE_CW = SQUARE[::-1]
RECT = [(0,0),(0.6,0),(0.6,0.2),(0,0.2)]        # CCW asymmetric edges
RECT_CW = RECT[::-1]

# --- preserved CYCLE-0007 behaviour ---
def test_loop_length_and_area():
    assert abs(loop_length(SQUARE)-1.8) < 1e-9
    assert abs(polygon_area(SQUARE)-0.2) < 1e-9

def test_resample_uniform():
    pts = resample_loop(SQUARE, 18)
    assert len(pts) == 18 and abs(loop_length(pts)-1.8) < 0.02

def test_distribute_ease_mean_and_ends():
    f = distribute_ease(10, 0.03)
    assert abs(sum(f)/len(f)-1.03) < 1e-9 and f[0] < f[5]

def test_notch_positions_arc_fractions():
    n = notch_positions(SQUARE, [0.0, 0.5])
    assert n[0]['point'] == (0.0, 0.0)
    assert abs(n[1]['arc_position_m']-0.9) < 1e-9

def test_deterministic():
    pieces = [('a',0.4,0.6),('b',0.4,0.6),('c',0.3,0.3)]
    assert marker_efficiency(pieces,1.4) == marker_efficiency(pieces,1.4)
    assert resample_loop(SQUARE,12) == resample_loop(SQUARE,12)

# --- A1 orientation hard gate ---
def test_seam_opposite_orientation_passes():
    r = seam_pair_report(SQUARE, SQUARE_CW)
    assert r['status'] == 'PASS' and r['opposite_winding_as_expected_for_mating']

def test_seam_identical_orientation_fails_hard():
    # CYCLE-0007 defect: this used to PASS with a diagnostic flag only.
    r = seam_pair_report(SQUARE, list(SQUARE))
    assert r['status'] == 'FAIL_ORIENTATION'
    assert r['suggested_mapping']['requires_caller_acceptance'] is True
    assert r['input_reversed_silently'] is False

def test_seam_identical_orientation_input_not_mutated():
    b = list(SQUARE); seam_pair_report(SQUARE, b)
    assert b == SQUARE

def test_seam_length_mismatch_distinct_status():
    big = [(x*1.2, y*1.2) for x, y in SQUARE_CW]
    assert seam_pair_report(SQUARE, big)['status'] == 'FAIL_LENGTH_MISMATCH'

def test_seam_ease_band_is_hold():
    slightly = [(x*1.035, y*1.035) for x, y in SQUARE_CW]
    assert seam_pair_report(SQUARE, slightly)['status'] == 'HOLD_EASE_REQUIRED'

def test_seam_reversed_start_index_cyclic_offset():
    penta = [(0,0),(0.6,0),(0.65,0.25),(0.3,0.45),(0,0.2)]  # asymmetric edges
    penta_cw = penta[::-1]
    rotated = penta_cw[1:] + penta_cw[:1]   # same loop, start index shifted
    r = seam_pair_report(penta, rotated)
    assert r['status'] == 'PASS' and len(r['cyclic_offset_candidates']) == 1

def test_seam_unequal_point_counts_pass_by_length():
    dense = resample_loop(SQUARE_CW, 40)
    r = seam_pair_report(SQUARE, dense)
    assert r['point_counts'] == [4, 40] and r['status'] in ('PASS','HOLD_EASE_REQUIRED')

def test_seam_duplicated_points_rejected():
    dup = [(0,0),(0.4,0),(0.4,0),(0.4,0.5),(0,0.5)]
    assert seam_pair_report(SQUARE, dup[::-1])['status'] == 'FAIL_INVALID_LOOP'

def test_seam_degenerate_loop_rejected():
    flat = [(0,0),(0.4,0),(0.8,0)]
    assert seam_pair_report(SQUARE, flat)['status'] == 'FAIL_INVALID_LOOP'

def test_seam_self_intersecting_rejected():
    bowtie = [(0,0),(0.4,0.5),(0.4,0),(0,0.5)]
    assert validate_loop(bowtie)['status'] == 'FAIL_INVALID_LOOP'

def test_seam_ambiguous_mapping_hold():
    # regular square: 4 cyclic alignments tie -> mapping must be declared
    r = seam_pair_report(SQUARE, SQUARE_CW, require_mapping=True)
    assert r['status'] == 'HOLD_AMBIGUOUS_MAPPING'

def test_seam_notch_order_pairing():
    ok = seam_pair_report(RECT, RECT_CW, notches_a=[0.25,0.5], notches_b=[0.5,0.75])
    assert ok['status'] == 'PASS'
    bad = seam_pair_report(RECT, RECT_CW, notches_a=[0.25,0.5], notches_b=[0.25,0.5])
    assert bad['status'] == 'FAIL_NOTCH_ORDER'
    cnt = seam_pair_report(RECT, RECT_CW, notches_a=[0.25], notches_b=[0.5,0.75])
    assert cnt['status'] == 'FAIL_NOTCH_ORDER'

# --- A2 angular distortion ---
def test_distortion_planar_isometric_zero():
    f3 = [((0,0,0),(0.4,0,0),(0.4,0.5,0)), ((0,0,0),(0.4,0.5,0),(0,0.5,0))]
    f2 = [((0,0),(0.4,0),(0.4,0.5)), ((0,0),(0.4,0.5),(0,0.5))]
    r = distortion_evaluate(f3, f2)
    assert r['status'] == 'PASS'
    assert r['angular_deviation_deg']['max'] < 1e-9
    assert r['edge_strain_abs']['max'] < 1e-9 and abs(r['area_ratio']-1) < 1e-9

def test_distortion_stretched_known_strain():
    f3 = [((0,0,0),(1,0,0),(0,1,0))]
    f2 = [((0,0),(1.1,0),(0,1))]            # +10% on one edge
    r = distortion_evaluate(f3, f2, fabric_stretch_ratio=0.05)
    assert r['status'] == 'HOLD_NOT_DEVELOPABLE'
    assert abs(r['edge_strain_signed']['max']-0.1) < 1e-9

def test_distortion_sheared_known_angular_deviation():
    # right triangle sheared: corner at origin 90deg -> atan-based angle
    f3 = [((0,0,0),(1,0,0),(0,1,0))]
    f2 = [((0,0),(1,0),(0.5,1))]
    r = distortion_evaluate(f3, f2, fabric_stretch_ratio=1.0,
                            max_angular_deviation_deg=5.0)
    expected = abs(90.0 - math.degrees(math.atan2(1.0, 0.5)))
    assert abs(r['angular_deviation_deg']['max']-expected) < 0.6
    assert r['status'] == 'HOLD_NOT_DEVELOPABLE'   # angular gate bites

def test_distortion_degenerate_counted_not_hidden():
    f3 = [((0,0,0),(1,0,0),(0,1,0)), ((0,0,0),(1,0,0),(2,0,0))]
    f2 = [((0,0),(1,0),(0,1)), ((0,0),(1,0),(2,0))]
    r = distortion_evaluate(f3, f2)
    assert r['degenerate_triangles'] == 1 and r['status'] != 'PASS'

def test_distortion_percentiles_and_units():
    f3 = [((0,0,0),(1,0,0),(0,1,0))]*4
    f2 = [((0,0),(1,0),(0,1))]*4
    r = distortion_evaluate(f3, f2)
    assert r['units']['angular_deviation'] == 'degrees'
    assert r['edge_strain_abs']['p95'] is not None

def test_develop_is_not_evaluate():
    assert develop_panel()['status'] == 'HOLD_NOT_IMPLEMENTED'
    assert 'not a flattening solver' in distortion_evaluate(
        [((0,0,0),(1,0,0),(0,1,0))], [((0,0),(1,0),(0,1))])['kind']

def test_triangulation_deterministic():
    assert triangulate_panel_deterministic(SQUARE) == triangulate_panel_deterministic(SQUARE)
    assert len(triangulate_panel_deterministic(SQUARE)) == 2

def test_flattening_alias_still_works():
    f3 = [((0,0,0.2),(0.3,0,0),(0,0.3,0))]
    f2 = [((0,0),(0.3,0),(0,0.3))]
    assert flattening_distortion(f3, f2, fabric_stretch_ratio=0.02)['status'] == 'HOLD_NOT_DEVELOPABLE'

# --- A3 cut contracts ---
def test_offset_expands_ccw_and_cw_preserving_orientation():
    cut = offset_polygon(SQUARE, 0.01)
    assert abs(polygon_area(cut)-0.42*0.52) < 1e-6 and signed_area(cut) > 0
    cut_cw = offset_polygon(SQUARE_CW, 0.01)
    assert abs(polygon_area(cut_cw)-0.42*0.52) < 1e-6 and signed_area(cut_cw) < 0

def test_cut_line_separate_from_stitch():
    r = cut_line_report(SQUARE, 0.01)
    assert r['status'] == 'PASS' and r['cut_line'] != r['stitch_line']
    assert r['cut_area_m2'] > r['stitch_area_m2']

def test_cut_zero_allowance_rejected():
    assert cut_line_report(SQUARE, 0.0)['status'] == 'FAIL_CUT_GEOMETRY'

def test_cut_narrow_feature_collapse_rejected():
    thin = [(0,0),(0.5,0),(0.5,0.02),(0,0.02)]
    r = cut_line_report(thin, -0.02)
    assert r['status'] == 'FAIL_CUT_GEOMETRY'
    assert any('COLLAPSE' in d for d in r['defects'])

def test_notch_corner_distance_contract():
    assert notch_report(SQUARE, [0.25,0.75])['status'] == 'PASS'
    assert notch_report(SQUARE, [0.001])['status'] == 'FAIL_NOTCH_PLACEMENT'
    assert notch_report(SQUARE, [0.75,0.25])['status'] == 'FAIL_NOTCH_PLACEMENT'

def test_grain_forbidden_rotation_rejected():
    assert grain_check(2,0)['status'] == 'PASS'
    assert grain_check(30,0)['status'] == 'FAIL_GRAIN'
    assert grain_check(90,0)['status'] == 'FAIL_GRAIN'           # forbidden
    assert grain_check(90,0,allowed_rotations_deg=(0,90))['status'] == 'PASS'
    assert grain_check(46,0,allow_bias=True)['status'] == 'PASS'
    assert grain_check(178,0)['status'] == 'PASS'

# --- A3 nesting baseline ---
def test_marker_basic_and_rotation_rule():
    pieces = [('front',0.45,0.7),('back',0.45,0.7),('sleeve',0.35,0.25)]
    r = marker_efficiency(pieces, 1.5)
    assert r['status'] == 'PASS' and 0 < r['efficiency_ratio'] < 1
    assert not placements_collide(r['placements'])
    wide = [('panel',1.6,0.5)]
    assert marker_efficiency(wide,1.5)['status'] == 'FAIL_PIECE_WIDER_THAN_FABRIC'
    assert marker_efficiency(wide,1.5,allow_rotation_90=True)['status'] == 'PASS'

def test_marker_grain_restricted_piece_not_rotated():
    piece = [{'name':'front','width_m':1.6,'height_m':0.5,'grain_restricted':True}]
    assert marker_efficiency(piece,1.5,allow_rotation_90=True)['status'] == 'FAIL_PIECE_WIDER_THAN_FABRIC'

def test_marker_concave_and_hole_net_area():
    l_shape = [(0,0),(0.6,0),(0.6,0.3),(0.3,0.3),(0.3,0.6),(0,0.6)]  # area .27
    piece = [{'name':'L','width_m':0.6,'height_m':0.6,'polygon':l_shape}]
    r = marker_efficiency(piece, 1.0, spacing_m=0.0)
    assert abs(r['used_area_m2']-0.27) < 1e-9
    holed = [{'name':'H','width_m':0.6,'height_m':0.6,
              'polygon':[(0,0),(0.6,0),(0.6,0.6),(0,0.6)],
              'holes':[[(0.2,0.2),(0.4,0.2),(0.4,0.4),(0.2,0.4)]]}]
    assert abs(marker_efficiency(holed,1.0,spacing_m=0.0)['used_area_m2']-0.32) < 1e-9

def test_marker_multiple_widths_and_spacing():
    pieces = [('a',0.7,0.5),('b',0.7,0.5)]
    r = marker_best_width(pieces, [0.8,1.5,2.0], spacing_m=0.01)
    assert r['status'] == 'PASS' and r['best_width_m'] in (0.8,1.5,2.0)
    for res in r['by_width'].values():
        if res['status'] == 'PASS':
            assert not placements_collide(res['placements'])

def test_config_tolerances_explicit():
    cfg = SmartCutConfig(max_mismatch_ratio=0.5, ease_allowance_ratio=0.0)
    big = [(x*1.2, y*1.2) for x, y in SQUARE_CW]
    assert seam_pair_report(SQUARE, big, config=cfg)['status'] == 'PASS'

if __name__ == '__main__':
    fns = [v for k, v in sorted(globals().items()) if k.startswith('test_')]
    for fn in fns:
        fn(); print('PASS', fn.__name__)
    print(f'{len(fns)}/{len(fns)} PASS')
