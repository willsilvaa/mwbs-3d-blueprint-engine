"""CYCLE-0003 audit (Mixar headless, custo zero). Opens a TEST COPY of the
v72 file, preserves the original (hash before/after), measures with the
scanner v2: effective Solidify thickness/offset per piece, robust sign
(UNKNOWN near body boundary / tangent / ray-parity disagreement), loop
classification by normalized coords + rig landmarks one-to-one, topology
quads/tris/ngons by region, test variant identified (triangulate +
4.0 mm solidify what-if) WITHOUT touching production meshes, and poses
(repouso/braco elevado/cotovelo/braco abaixado/joelho/agachamento) with
armature + driven shape keys evaluated in the copy. Scanner only
measures; production geometry hash before/after must match.
Run: mixar -b --python cycle0003_audit.py -- <run_id>
Layout on PC: cycle0003/cycle0003_audit.py + cycle0003/scanner/ +
cycle0003/garment-forge-validation/ (same as delivered source/).
"""
import base64
import hashlib
import json
import math
import shutil
import sys
from collections import Counter
from pathlib import Path

import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from mathutils.kdtree import KDTree

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE / 'scanner'))
sys.path.insert(0, str(HERE / 'garment-forge-validation'))
from anatomical_proximity import (  # noqa: E402
    METRIC_DEFINITIONS, REGIONS, assert_modifier_matches_json,
    body_normal_sanity, classify_boundary_loops_v2, classify_sign,
    clearance_from_signed, ray_parity_inside, solidify_effective, summarize)
from fitting_validation import validate_fitting  # noqa: E402

RUN_ID = sys.argv[sys.argv.index('--') + 1] if '--' in sys.argv else 'run1'
HOME = Path.home()
PROJ = HOME / 'MWBS-VIDEO-STUDIO' / '01_PROJETOS' / 'TREINAMENTO_3D_RODADA_01'
ORIGINAL = PROJ / 'homem-human-v72-blueprint-fit.blend'
COPY = PROJ / 'homem-human-v72-blueprint-fit_CYCLE0003_TESTCOPY.blend'
OUT = PROJ / 'cycle0003_out'
OUT.mkdir(exist_ok=True)


def sha256_file(p):
    h = hashlib.sha256()
    with open(p, 'rb') as f:
        for chunk in iter(lambda: f.read(1 << 20), b''):
            h.update(chunk)
    return h.hexdigest()


def mesh_hash(obj):
    h = hashlib.sha256()
    for v in obj.data.vertices:
        h.update(('%.6f,%.6f,%.6f;' % tuple(v.co)).encode())
    if obj.data.shape_keys:
        for k in obj.data.shape_keys.key_blocks:
            h.update(k.name.encode())
            for d in k.data:
                h.update(('%.6f,%.6f,%.6f;' % tuple(d.co)).encode())
    for p in obj.data.polygons:
        h.update((','.join(str(i) for i in p.vertices) + ';').encode())
    return h.hexdigest()


def seg_dist(p, a, b):
    ab = b - a
    t = max(0.0, min(1.0, (p - a).dot(ab) / max(ab.length_squared, 1e-9)))
    return (p - (a + ab * t)).length, t


def region_of(kind, p, bones):
    """Region label from REST local position (stable per vertex index),
    carried from Fit v72 region_of."""
    side = 'L' if p.x >= 0 else 'R'
    if kind == 'sueter':
        if p.z >= 1.545 and abs(p.x) < 0.115:
            return 'gola_pescoco'
        sh = bones['upperarm_' + side].head_local
        el = bones['lowerarm_' + side].head_local
        wr = bones['hand_' + side].head_local
        d_up, t_up = seg_dist(p, sh, el)
        d_lo, t_lo = seg_dist(p, el, wr)
        if abs(p.x) > 0.165 and min(d_up, d_lo) < 0.115:
            if d_lo < d_up:
                if t_lo > 0.82:
                    return 'punho'
                if t_lo < 0.18:
                    return 'cotovelo'
                return 'antebraco'
            if t_up > 0.82:
                return 'cotovelo'
            return 'braco_superior'
        if p.z >= 1.415 and abs(p.x) > 0.125:
            return 'ombro'
        if p.z >= 1.285:
            return 'costas' if p.y > 0.015 else 'peito'
        if p.z >= 1.115:
            return 'costas' if p.y > 0.015 else 'abdomen'
        return 'barra_sueter'
    if p.z >= 0.985:
        return 'cintura_cos'
    if abs(p.x) < 0.038 and 0.80 <= p.z < 0.985:
        return 'gancho'
    if p.z >= 0.865:
        return 'quadril'
    if p.z >= 0.615:
        return 'coxa'
    if p.z >= 0.465:
        return 'joelho'
    if p.z >= 0.205:
        return 'panturrilha'
    return 'tornozelo_barra'


def edge_face_map(mesh):
    counts, edge_faces = {}, {}
    for poly in mesh.polygons:
        vs = list(poly.vertices)
        for a, b in zip(vs, vs[1:] + vs[:1]):
            key = tuple(sorted((a, b)))
            counts[key] = counts.get(key, 0) + 1
            edge_faces.setdefault(key, []).append(poly.index)
    return counts, edge_faces


def ordered_loop(adj, start):
    """Walk a boundary component in order when it is a simple cycle."""
    order, prev, cur = [start], None, start
    for _ in range(len(adj) + 2):
        nxt = [n for n in adj[cur] if n != prev]
        if not nxt:
            break
        prev, cur = cur, nxt[0]
        if cur == start:
            break
        order.append(cur)
    return order


def topology(obj, kind, bones):
    mesh = obj.data
    counts, edge_faces = edge_face_map(mesh)
    boundary = [e for e, c in counts.items() if c == 1]
    loose = [e for e in mesh.edges if tuple(sorted(e.vertices)) not in counts]
    nonmanifold = [e for e, c in counts.items() if c > 2]
    adj = {}
    for a, b in boundary:
        adj.setdefault(a, []).append(b)
        adj.setdefault(b, []).append(a)
    seen, loops = set(), []
    for start in adj:
        if start in seen:
            continue
        stack, comp = [start], []
        while stack:
            v = stack.pop()
            if v in seen:
                continue
            seen.add(v)
            comp.append(v)
            stack.extend(adj[v])
        order = ordered_loop(adj, comp[0])
        pts = [mesh.vertices[i].co for i in order]
        centroid = [sum(p[i] for p in pts) / len(pts) for i in range(3)]
        # Newell normal of the ordered loop
        n = Vector((0, 0, 0))
        for a, b in zip(pts, pts[1:] + pts[:1]):
            n.x += (a.y - b.y) * (a.z + b.z)
            n.y += (a.z - b.z) * (a.x + b.x)
            n.z += (a.x - b.x) * (a.y + b.y)
        perimeter = sum((b - a).length for a, b in zip(pts, pts[1:] + pts[:1]))
        loops.append({
            'edges': sum(1 for a, b in boundary if a in set(comp)),
            'vertices': len(comp),
            'centroid': [round(c, 4) for c in centroid],
            'bbox_size_m': [round(max(p[i] for p in pts) - min(p[i] for p in pts), 4)
                            for i in range(3)],
            'normal': [round(x, 4) for x in (n.normalized() if n.length else Vector((0, 0, 1)))],
            'perimetro_m': round(perimeter, 4),
        })
    opposite = []
    for key, faces in edge_faces.items():
        if len(faces) == 2:
            dot = mesh.polygons[faces[0]].normal.dot(mesh.polygons[faces[1]].normal)
            if dot < 0:
                opposite.append({'edge': list(key), 'faces': faces,
                                 'normal_dot': round(dot, 4)})
    by_size = Counter(len(p.vertices) for p in mesh.polygons)
    ngon_sizes = Counter(len(p.vertices) for p in mesh.polygons if len(p.vertices) > 4)
    tris_by_region, ngons_by_region = Counter(), Counter()
    for p in mesh.polygons:
        if len(p.vertices) == 3:
            tris_by_region[region_of(kind, p.center, bones)] += 1
        elif len(p.vertices) > 4:
            ngons_by_region[region_of(kind, p.center, bones)] += 1
    return {
        'vertices': len(mesh.vertices), 'faces': len(mesh.polygons),
        'quads': by_size.get(4, 0), 'tris': by_size.get(3, 0),
        'ngons': sum(v for k, v in by_size.items() if k > 4),
        'ngon_vertex_counts': {str(k): v for k, v in sorted(ngon_sizes.items())},
        'topologia_quad_integral': by_size.get(3, 0) == 0 and all(
            k <= 4 for k in by_size),
        'tris_por_regiao': dict(sorted(tris_by_region.items())),
        'ngons_por_regiao': dict(sorted(ngons_by_region.items())),
        'boundary_edges_1face': len(boundary),
        'loose_edges_0faces': len(loose),
        'non_manifold_edges_3plus_faces': len(nonmanifold),
        'opposite_normal_adjacent_pairs_dot_lt_0': len(opposite),
        'opposite_normal_strong_pairs_dot_lt_minus_0_5':
            sum(1 for o in opposite if o['normal_dot'] < -0.5),
        'boundary_loops_raw': sorted(loops, key=lambda l: -l['edges']),
    }


def landmarks_for(kind, bones, height_m):
    """Anatomical landmarks from rig bone heads (rest), expected loop
    diagonal scaled by body height (reference height 1.83 m)."""
    s = height_m / 1.83
    def head(name):
        return list(bones[name].head_local)
    def direction(a, b):
        d = Vector(head(b)) - Vector(head(a))
        return list(d.normalized()) if d.length else [0, 0, 1]
    if kind == 'sueter':
        neck, pelvis = head('neck'), head('pelvis')
        return {
            'gola': {'position': [neck[0], neck[1], neck[2] - 0.02],
                     'normal': [0, 0, 1], 'expected_diagonal_m': 0.21 * s,
                     'fonte': 'bone neck head -2cm z'},
            'punho_L': {'position': list(Vector(head('hand_L')) - Vector(direction('lowerarm_L', 'hand_L')) * 0.03),
                        'normal': direction('lowerarm_L', 'hand_L'),
                        'expected_diagonal_m': 0.12 * s, 'fonte': 'bone hand_L head'},
            'punho_R': {'position': list(Vector(head('hand_R')) - Vector(direction('lowerarm_R', 'hand_R')) * 0.03),
                        'normal': direction('lowerarm_R', 'hand_R'),
                        'expected_diagonal_m': 0.12 * s, 'fonte': 'bone hand_R head'},
            'barra_sueter': {'position': [pelvis[0], pelvis[1], pelvis[2] + 0.13],
                             'normal': [0, 0, 1], 'expected_diagonal_m': 0.44 * s,
                             'fonte': 'bone pelvis head +13cm z'},
        }
    pelvis = head('pelvis')
    return {
        'cintura_cos': {'position': [pelvis[0], pelvis[1], pelvis[2] + 0.11],
                        'normal': [0, 0, 1], 'expected_diagonal_m': 0.44 * s,
                        'fonte': 'bone pelvis head +11cm z'},
        'barra_perna_L': {'position': list(Vector(head('foot_L')) + Vector((0, 0, 0.02))),
                          'normal': direction('calf_L', 'foot_L'),
                          'expected_diagonal_m': 0.21 * s, 'fonte': 'bone foot_L head +2cm z'},
        'barra_perna_R': {'position': list(Vector(head('foot_R')) + Vector((0, 0, 0.02))),
                          'normal': direction('calf_R', 'foot_R'),
                          'expected_diagonal_m': 0.21 * s, 'fonte': 'bone foot_R head +2cm z'},
    }


def evaluated_mesh(obj):
    dg = bpy.context.evaluated_depsgraph_get()
    ev = obj.evaluated_get(dg)
    mesh = ev.to_mesh()
    verts = [Vector(v.co) for v in mesh.vertices]
    polys = [tuple(p.vertices) for p in mesh.polygons]
    normals = [Vector(p.normal) for p in mesh.polygons]
    ev.to_mesh_clear()
    return verts, polys, normals


def ray_hit_count(bvh, origin, direction):
    count, org = 0, Vector(origin)
    for _ in range(64):
        loc, _n, _i, dist = bvh.ray_cast(org, direction)
        if loc is None:
            break
        count += 1
        org = loc + Vector(direction) * 1e-4
    return count


POSES = {
    # bone -> XYZ euler degrees; repouso = neutral standing (drivers ~0)
    'repouso': {'upperarm_L': (0, 0, -22), 'upperarm_R': (0, 0, 22),
                'lowerarm_L': (8, 0, 0), 'lowerarm_R': (8, 0, 0)},
    'braco_elevado': {'upperarm_L': (0, 0, 80), 'upperarm_R': (0, 0, -80),
                      'lowerarm_L': (8, 0, 0), 'lowerarm_R': (8, 0, 0)},
    'cotovelo_flexionado': {'upperarm_L': (0, 0, -22), 'upperarm_R': (0, 0, 22),
                            'lowerarm_L': (105, 0, 0), 'lowerarm_R': (105, 0, 0)},
    'braco_abaixado': {'upperarm_L': (0, 0, -58), 'upperarm_R': (0, 0, 58),
                       'lowerarm_L': (8, 0, 0), 'lowerarm_R': (8, 0, 0)},
    'joelho_flexionado': {'upperarm_L': (0, 0, -22), 'upperarm_R': (0, 0, 22),
                          'lowerarm_L': (8, 0, 0), 'lowerarm_R': (8, 0, 0),
                          'thigh_L': (45, 0, 0), 'calf_L': (-90, 0, 0)},
    'agachamento': {'upperarm_L': (0, 0, -22), 'upperarm_R': (0, 0, 22),
                    'lowerarm_L': (8, 0, 0), 'lowerarm_R': (8, 0, 0),
                    'thigh_L': (55, 0, 0), 'thigh_R': (55, 0, 0),
                    'calf_L': (-75, 0, 0), 'calf_R': (-75, 0, 0),
                    'spine03': (18, 0, 0)},
}


def main():
    report = {'run_id': RUN_ID, 'metric_definitions': METRIC_DEFINITIONS,
              'ordem': 'OUTBOX_CHATGPT/ORDENS/CYCLE-0002/AUDIT-RESULT.md commit 26a1398 itens 3-8'}
    assert ORIGINAL.is_file(), f'original missing: {ORIGINAL}'
    report['original_file'] = ORIGINAL.name
    report['original_sha256_before'] = sha256_file(ORIGINAL)
    report['original_size_bytes'] = ORIGINAL.stat().st_size
    shutil.copy2(ORIGINAL, COPY)
    report['test_copy_file'] = COPY.name
    report['test_copy_sha256_as_copied'] = sha256_file(COPY)
    report['copy_identical_to_original'] = (
        report['test_copy_sha256_as_copied'] == report['original_sha256_before'])

    bpy.ops.wm.open_mainfile(filepath=str(COPY))
    sc = bpy.context.scene
    report['active_file'] = Path(bpy.data.filepath).name
    report['scene'] = sc.name
    report['units'] = {'system': sc.unit_settings.system,
                       'scale_length': sc.unit_settings.scale_length,
                       'length_unit': sc.unit_settings.length_unit}
    report['mixar_blender_version'] = bpy.app.version_string
    report['frame_no_arquivo'] = sc.frame_current

    body = bpy.data.objects['m_la01']
    arm = bpy.data.objects['m_la01_skeleton']
    garments = [(bpy.data.objects['GF_homem_roupa_sueter'], 'sueter'),
                (bpy.data.objects['GF_homem_roupa_calca'], 'calca')]
    bones = arm.data.bones
    hashes_before = {o.name: mesh_hash(o) for o in [body] + [g for g, _ in garments]}
    report['geometry_hash_before'] = hashes_before

    # body bbox / height (rest local)
    bverts = [v.co for v in body.data.vertices]
    bbox_min = [min(v[i] for v in bverts) for i in range(3)]
    bbox_max = [max(v[i] for v in bverts) for i in range(3)]
    bbox_size = [bbox_max[i] - bbox_min[i] for i in range(3)]
    height_m = bbox_size[2]
    report['corpo'] = {'objeto': body.name, 'vertices': len(bverts),
                       'faces': len(body.data.polygons),
                       'bbox_min_m': [round(x, 4) for x in bbox_min],
                       'bbox_size_m': [round(x, 4) for x in bbox_size],
                       'altura_m': round(height_m, 4)}

    # --- body normal sanity + boundary segments (rest) ---
    counts, edge_faces = edge_face_map(body.data)
    opposite_body = sum(
        1 for faces in edge_faces.values() if len(faces) == 2 and
        body.data.polygons[faces[0]].normal.dot(body.data.polygons[faces[1]].normal) < 0)
    centroid = sum(bverts, Vector((0, 0, 0))) / len(bverts)
    inward = sum(1 for p in body.data.polygons
                 if p.normal.dot(p.center - centroid) < 0)
    report['corpo']['sanidade_normais'] = body_normal_sanity(
        list(counts.values()), opposite_body, len(body.data.polygons), inward)
    boundary_segs = [(body.data.vertices[a].co.copy(), body.data.vertices[b].co.copy())
                     for (a, b), c in counts.items() if c == 1]
    report['corpo']['boundary_segments'] = len(boundary_segs)

    def dist_to_boundary(p, kd, segs):
        if not segs:
            return None
        best = None
        for _co, idx, _d in kd.find_n(p, 8):
            d, _t = seg_dist(p, segs[idx][0], segs[idx][1])
            best = d if best is None or d < best else best
        return best * 1000.0

    # --- controlled sign samples: normal sign vs ray parity (rest body) ---
    body_bvh_rest = BVHTree.FromPolygons(
        [tuple(v) for v in bverts],
        [tuple(p.vertices) for p in body.data.polygons])
    kd_rest = KDTree(len(boundary_segs)) if boundary_segs else None
    if kd_rest:
        for i, (a, b) in enumerate(boundary_segs):
            kd_rest.insert((a + b) / 2, i)
        kd_rest.balance()
    dirs = [Vector(d) for d in ((1, 0, 0), (-1, 0, 0), (0, 1, 0),
                                (0, -1, 0), (0, 0, 1), (0, 0, -1))]
    controlled = {}
    for off_mm in (20.0, -20.0, 3.0):
        agree = disagree = unknown = total = 0
        reason_counts = Counter()
        for fi in range(0, len(body.data.polygons), 37):
            poly = body.data.polygons[fi]
            p = poly.center + poly.normal * (off_mm / 1000.0)
            loc, nrm, _idx, dist = body_bvh_rest.find_nearest(p)
            if loc is None:
                continue
            delta = p - loc
            dot_unit = delta.normalized().dot(nrm) if delta.length else 0.0
            hits = [ray_hit_count(body_bvh_rest, p, d) for d in dirs]
            parity = ray_parity_inside(hits)
            label, _reason = classify_sign(
                dist * 1000, dot_unit,
                dist_to_boundary(p, kd_rest, boundary_segs) if kd_rest else None,
                parity)
            total += 1
            reason_counts[_reason] += 1
            expected = 'OUTSIDE' if off_mm > 0 else 'INSIDE'
            if label == 'UNKNOWN':
                unknown += 1
            elif label == expected:
                agree += 1
            else:
                disagree += 1
        controlled[f'offset_{off_mm:+.0f}mm'] = {
            'amostras': total, 'concorda_com_esperado': agree,
            'discorda': disagree, 'unknown': unknown,
            'motivos': dict(reason_counts)}
    report['sinal_amostras_controladas'] = {
        'metodo': 'centro de face do corpo +/- normal; sinal por normal vs ray parity 6 direcoes; perto de borda (<8mm) = UNKNOWN',
        'resultados': controlled}

    # --- per-piece: modifier, topology, loops, variant ---
    report['pecas'] = {}
    piece_info = {}
    for obj, kind in garments:
        solid = next((m for m in obj.modifiers if m.type == 'SOLIDIFY'), None)
        assert solid is not None, f'sem Solidify: {obj.name}'
        eff = solidify_effective(solid.thickness, solid.offset)
        topo = topology(obj, kind, bones)
        loops_raw = topo.pop('boundary_loops_raw')
        landmarks = landmarks_for(kind, bones, height_m)
        loops, missing = classify_boundary_loops_v2(
            loops_raw, landmarks, bbox_min, bbox_size, height_m)
        topo['boundary_loops'] = loops
        topo['landmarks_rig'] = landmarks
        topo['boundary_intentional_edges'] = sum(
            l['edges'] for l in loops if l['intencional'])
        topo['boundary_unknown_review_edges'] = sum(
            l['edges'] for l in loops if not l['intencional'])
        topo['expected_openings_missing'] = missing
        piece = {
            'kind': kind,
            'modifiers': [{'name': m.name, 'type': m.type} for m in obj.modifiers],
            'solidify_efetivo': eff,
            'espessura_tecido_mm': eff['thickness_mm'],
            'shape_keys': [k.name for k in obj.data.shape_keys.key_blocks]
            if obj.data.shape_keys else [],
            'topologia': topo,
        }
        # test must fail on divergence: verify now, in the same copy
        assert_modifier_matches_json(piece, solid.thickness, solid.offset)
        piece['json_confere_com_modifier'] = True
        report['pecas'][obj.name] = piece
        piece_info[obj.name] = (obj, kind, eff)
        print('CYCLE0003_PECA', obj.name, 'thickness_mm', eff['thickness_mm'],
              'offset', eff['offset'], 'quads', topo['quads'], 'tris',
              topo['tris'], 'ngons', topo['ngons'], 'loops_intencionais',
              topo['boundary_intentional_edges'], 'unknown',
              topo['boundary_unknown_review_edges'], flush=True)

    # --- identified test variant (copy only; production untouched) ---
    variants = {}
    for obj, kind, eff in piece_info.values():
        var = obj.copy()
        var.data = obj.data.copy()
        var.name = f'VAR_TESTE_CYCLE0003_{kind}_triangulate_solidify4mm'
        sc.collection.objects.link(var)
        tri = var.modifiers.new('VAR_triangulate', 'TRIANGULATE')
        vsolid = next(m for m in var.modifiers if m.type == 'SOLIDIFY')
        vsolid.thickness = 0.004
        vverts, vpolys, _vn = evaluated_mesh(var)
        by_size = Counter(len(p) for p in vpolys)
        variants[obj.name] = {
            'variante': var.name,
            'identificacao': 'variante de TESTE na copia; producao nao alterada',
            'antes': {'quads': report['pecas'][obj.name]['topologia']['quads'],
                      'tris': report['pecas'][obj.name]['topologia']['tris'],
                      'ngons': report['pecas'][obj.name]['topologia']['ngons'],
                      'thickness_mm': eff['thickness_mm'], 'offset': eff['offset']},
            'depois_avaliado': {'vertices': len(vverts), 'faces': len(vpolys),
                                'quads': by_size.get(4, 0), 'tris': by_size.get(3, 0),
                                'ngons': sum(v for k, v in by_size.items() if k > 4),
                                'thickness_mm': 4.0, 'offset': vsolid.offset},
            'delta_folga_interna_mm_vs_producao': round(
                clearance_from_signed(0, 4.0, vsolid.offset)
                - clearance_from_signed(0, eff['thickness_mm'], eff['offset']), 4),
            'nota': 'triangulate elimina ngons ao custo de tris; nao e recomendacao de producao, fluxo ombro/cava/cotovelo requer revisao manual',
        }
        var.hide_render = True
    report['variante_teste'] = variants

    # --- poses: armature + driven shape keys evaluated in the copy ---
    if arm.animation_data:
        arm.animation_data.action = None
    # measurement configuration in copy only: body armature-only surface;
    # garment base = armature+shapekey (solidify toggled for base/shell)
    body_mod_state = {}
    for m in body.modifiers:
        body_mod_state[m.name] = m.show_viewport
        if m.type != 'ARMATURE':
            m.show_viewport = False
    rest_regions = {name: [region_of(kind, v.co, bones) for v in obj.data.vertices]
                    for name, (obj, kind, _e) in piece_info.items()}
    report['poses'] = {}
    for pose_name, pose_bones in POSES.items():
        for pb in arm.pose.bones:
            pb.rotation_mode = 'XYZ'
            pb.rotation_euler = (0, 0, 0)
            pb.location = (0, 0, 0)
            pb.scale = (1, 1, 1)
        for bone, deg in pose_bones.items():
            arm.pose.bones[bone].rotation_euler = tuple(math.radians(d) for d in deg)
        bpy.context.view_layer.update()
        bverts_p, bpolys_p, _bn = evaluated_mesh(body)
        body_bvh = BVHTree.FromPolygons([tuple(v) for v in bverts_p],
                                        [tuple(p) for p in bpolys_p])
        # boundary segments of evaluated body: reuse rest topology indices
        segs_p = [(bverts_p[a], bverts_p[b]) for (a, b), c in counts.items() if c == 1]
        kd = KDTree(len(segs_p)) if segs_p else None
        if kd:
            for i, (a, b) in enumerate(segs_p):
                kd.insert((a + b) / 2, i)
            kd.balance()
        pose_report = {
            'bones_graus': {k: list(v) for k, v in pose_bones.items()},
            'shape_keys_efetivos': {},
            'pecas': {},
        }
        for name, (obj, kind, eff) in piece_info.items():
            if obj.data.shape_keys:
                pose_report['shape_keys_efetivos'][name] = {
                    k.name: round(k.value, 4)
                    for k in obj.data.shape_keys.key_blocks if k.name != 'Basis'}
            solid = next(m for m in obj.modifiers if m.type == 'SOLIDIFY')
            solid.show_viewport = False
            bpy.context.view_layer.update()
            gverts, gpolys, _gn = evaluated_mesh(obj)
            solid.show_viewport = True
            bpy.context.view_layer.update()
            sverts, spolys, _sn = evaluated_mesh(obj)
            garment_bvh = BVHTree.FromPolygons([tuple(v) for v in gverts],
                                               [tuple(p) for p in gpolys])
            shell_bvh = BVHTree.FromPolygons([tuple(v) for v in sverts],
                                             [tuple(p) for p in spolys])
            samples, unsigned, unknown, no_corr, reasons = {}, {}, {}, {}, Counter()
            min_boundary_mm = None
            for vi, p in enumerate(gverts):
                region = rest_regions[name][vi] if vi < len(rest_regions[name]) else 'desconhecida'
                loc, nrm, _idx, dist = body_bvh.find_nearest(p)
                if loc is None or dist > 0.10:
                    no_corr[region] = no_corr.get(region, 0) + 1
                    continue
                delta = p - loc
                dot_unit = delta.normalized().dot(nrm) if delta.length else 0.0
                db = dist_to_boundary(p, kd, segs_p) if kd else None
                if db is not None:
                    min_boundary_mm = db if min_boundary_mm is None else min(min_boundary_mm, db)
                label, reason = classify_sign(dist * 1000, dot_unit, db)
                unsigned.setdefault(region, []).append(dist * 1000)
                if label == 'UNKNOWN':
                    unknown[region] = unknown.get(region, 0) + 1
                    reasons[reason] += 1
                    continue
                signed_mm = dist * 1000 if label == 'OUTSIDE' else -dist * 1000
                samples.setdefault(region, []).append(clearance_from_signed(
                    signed_mm, eff['thickness_mm'], eff['offset']))
            validation = validate_fitting(samples, eff['thickness_mm'],
                                          eff['offset'], unknown)
            for region, stats in validation['regioes'].items():
                stats['sem_correspondencia'] = no_corr.get(region, 0)
                stats['distancia_nao_assinada'] = summarize(unsigned.get(region, []))
            all_inner = [x for xs in samples.values() for x in xs]
            all_unsigned = [x for xs in unsigned.values() for x in xs]
            pose_report['pecas'][name] = {
                'scanner': validation,
                'geral_folga_interna_conhecida': summarize(all_inner),
                'geral_distancia_nao_assinada': summarize(all_unsigned),
                'sinal_unknown_total': sum(unknown.values()),
                'sinal_unknown_motivos': dict(reasons),
                'distancia_minima_borda_corpo_mm': round(min_boundary_mm, 3) if min_boundary_mm is not None else None,
                'intersecoes_vertices_total':
                    sum(1 for v in all_inner if v < 0),
                'intersecoes_faces_bvh_base': len(garment_bvh.overlap(body_bvh)),
                'intersecoes_faces_bvh_solidificado': len(shell_bvh.overlap(body_bvh)),
                'sem_correspondencia_total': sum(no_corr.values()),
            }
            print('CYCLE0003_POSE', pose_name, name, 'mediana',
                  pose_report['pecas'][name]['geral_folga_interna_conhecida'].get('mediana_mm'),
                  'unknown', sum(unknown.values()), 'overlap_base',
                  pose_report['pecas'][name]['intersecoes_faces_bvh_base'],
                  'overlap_shell',
                  pose_report['pecas'][name]['intersecoes_faces_bvh_solidificado'],
                  flush=True)
        report['poses'][pose_name] = pose_report
    for m in body.modifiers:
        m.show_viewport = body_mod_state[m.name]

    hashes_after = {o.name: mesh_hash(o) for o in [body] + [g for g, _ in garments]}
    report['geometry_hash_after'] = hashes_after
    report['geometry_unchanged_producao'] = hashes_before == hashes_after
    report['original_sha256_after'] = sha256_file(ORIGINAL)
    report['original_preserved'] = (
        report['original_sha256_after'] == report['original_sha256_before'])
    report['fitting_aprovado'] = False
    report['status'] = 'HOLD'

    # --- renders per pose (copy only, not saved) ---
    audit_names = {body.name} | {g.name for g, _ in garments}
    for o in sc.objects:
        o.hide_render = o.name not in audit_names
    arm.hide_render = True
    sc.render.engine = 'CYCLES'
    sc.cycles.samples = 8
    sc.cycles.device = 'CPU'
    sc.cycles.use_denoising = True
    sc.render.image_settings.file_format = 'JPEG'
    sc.render.image_settings.quality = 88
    world = sc.world or bpy.data.worlds.new('World')
    sc.world = world
    world.use_nodes = True
    bg = world.node_tree.nodes.get('Background')
    if bg:
        bg.inputs[0].default_value = (0.62, 0.64, 0.67, 1)
        bg.inputs[1].default_value = 0.6
    sun_data = bpy.data.lights.new('AUDIT3_sun', 'SUN')
    sun_data.energy = 3.0
    sun = bpy.data.objects.new('AUDIT3_sun', sun_data)
    sc.collection.objects.link(sun)
    sun.rotation_euler = (math.radians(50), 0, math.radians(-30))
    cam_data = bpy.data.cameras.new('AUDIT3_cam')
    cam = bpy.data.objects.new('AUDIT3_cam', cam_data)
    sc.collection.objects.link(cam)
    sc.camera = cam
    cam_data.type = 'ORTHO'

    def render(name, center, direction, ortho, res=(480, 640)):
        loc = Vector(center) + Vector(direction) * 4.0
        cam.location = loc
        cam.rotation_euler = (Vector(center) - loc).to_track_quat('-Z', 'Y').to_euler()
        cam_data.ortho_scale = ortho
        sc.render.resolution_x, sc.render.resolution_y = res
        sc.render.resolution_percentage = 100
        path = OUT / f'{name}.jpg'
        sc.render.filepath = str(path)
        bpy.ops.render.render(write_still=True)
        (OUT / f'{name}.jpg.b64.txt').write_text(
            base64.b64encode(path.read_bytes()).decode())
        print('CYCLE0003_RENDER', name, path.stat().st_size, flush=True)
        return {'file': path.name, 'bytes': path.stat().st_size,
                'sha256': sha256_file(path)}

    renders = {}
    views = [
        ('repouso', '01-repouso-frontal', (0, 0, 0.92), (0, -1, 0), 2.05, (480, 640)),
        ('braco_elevado', '02-braco-elevado-frontal', (0, 0, 1.0), (0, -1, 0), 2.3, (480, 640)),
        ('cotovelo_flexionado', '03-cotovelo-frontal', (0, 0, 0.92), (0, -1, 0), 2.05, (480, 640)),
        ('braco_abaixado', '04-braco-abaixado-frontal', (0, 0, 0.92), (0, -1, 0), 2.05, (480, 640)),
        ('joelho_flexionado', '05-joelho-lateral', (0, 0, 0.88), (1, 0, 0), 2.05, (480, 640)),
        ('agachamento', '06-agachamento-lateral', (0, 0, 0.88), (1, 0, 0), 2.05, (480, 640)),
        ('braco_elevado', '07-close-ombro-cava-elevado', (0.24, 0, 1.45), (0.4, -1, 0.15), 0.6, (640, 480)),
        ('cotovelo_flexionado', '08-close-cotovelo', (0.42, 0, 1.3), (0.4, -1, 0), 0.5, (640, 480)),
        ('agachamento', '09-close-gancho-agachamento', (0, 0, 0.8), (0, -1, 0.1), 0.6, (640, 480)),
        ('joelho_flexionado', '10-close-joelho', (0.13, 0, 0.55), (0.2, -1, 0), 0.5, (640, 480)),
    ]
    for pose_name, view, center, direction, ortho, res in views:
        for pb in arm.pose.bones:
            pb.rotation_mode = 'XYZ'
            pb.rotation_euler = (0, 0, 0)
            pb.location = (0, 0, 0)
            pb.scale = (1, 1, 1)
        for bone, deg in POSES[pose_name].items():
            arm.pose.bones[bone].rotation_euler = tuple(math.radians(d) for d in deg)
        bpy.context.view_layer.update()
        renders[view] = render(f'cycle0003-{view}', center, direction, ortho, res)
    report['renders'] = renders

    # save the identified test copy (variant + audit state) AFTER measuring
    bpy.ops.wm.save_mainfile(filepath=str(COPY))
    report['test_copy_sha256_saved'] = sha256_file(COPY)
    report['original_sha256_final'] = sha256_file(ORIGINAL)
    report['original_preserved_final'] = (
        report['original_sha256_final'] == report['original_sha256_before'])

    out_json = OUT / f'cycle0003-metrics-{RUN_ID}.json'
    out_json.write_text(json.dumps(report, indent=1, ensure_ascii=False, sort_keys=True))
    print('CYCLE0003_DONE', RUN_ID, out_json.name, flush=True)


main()
