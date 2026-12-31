"""CYCLE-0002 audit (Mixar headless). Opens a TEST COPY of the v72 file,
preserves the original, builds isolated audit collection, measures signed
distance/topology, renders multiview + close-ups. Geometry never edited.
Run: mixar -b --python cycle0002_audit.py -- <run_id>
"""
import base64
import hashlib
import json
import math
import os
import shutil
import sys
from pathlib import Path

import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE / 'scanner'))
sys.path.insert(0, str(HERE / 'garment-forge-validation'))
from anatomical_proximity import (METRIC_DEFINITIONS, REGIONS,  # noqa: E402
                                  classify_boundary_loops, summarize)
from fitting_validation import validate_fitting  # noqa: E402

RUN_ID = sys.argv[sys.argv.index('--') + 1] if '--' in sys.argv else 'run1'
HOME = Path.home()
PROJ = HOME / 'MWBS-VIDEO-STUDIO' / '01_PROJETOS' / 'TREINAMENTO_3D_RODADA_01'
ORIGINAL = PROJ / 'homem-human-v72-blueprint-fit.blend'
COPY = PROJ / 'homem-human-v72-blueprint-fit_CYCLE0002_TESTCOPY.blend'
OUT = PROJ / 'cycle0002_out'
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
    for p in obj.data.polygons:
        h.update((','.join(str(i) for i in p.vertices) + ';').encode())
    return h.hexdigest()


# --- region classification carried from Fit v72 (fit_v72_common.region_of)
def seg_dist(p, a, b):
    ab = b - a
    t = max(0.0, min(1.0, (p - a).dot(ab) / max(ab.length_squared, 1e-9)))
    return (p - (a + ab * t)).length, t


def region_of(kind, p, bones):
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


def topology(obj):
    mesh = obj.data
    counts = {}
    edge_faces = {}
    for poly in mesh.polygons:
        vs = list(poly.vertices)
        for a, b in zip(vs, vs[1:] + vs[:1]):
            key = tuple(sorted((a, b)))
            counts[key] = counts.get(key, 0) + 1
            edge_faces.setdefault(key, []).append(poly.index)
    boundary = [e for e, c in counts.items() if c == 1]
    loose = [e for e in mesh.edges if tuple(sorted(e.vertices)) not in counts]
    nonmanifold = [e for e, c in counts.items() if c > 2]
    # boundary loops = connected components of boundary graph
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
        pts = [mesh.vertices[i].co for i in comp]
        centroid = [round(sum(p[i] for p in pts) / len(pts), 4) for i in range(3)]
        loops.append({
            'edges': sum(1 for a, b in boundary if a in set(comp)),
            'vertices': len(comp),
            'centroid': centroid,
            'bbox_size_m': [round(max(p[i] for p in pts) - min(p[i] for p in pts), 4)
                            for i in range(3)],
        })
    opposite = []
    for key, faces in edge_faces.items():
        if len(faces) == 2:
            n1 = mesh.polygons[faces[0]].normal
            n2 = mesh.polygons[faces[1]].normal
            if n1.dot(n2) < 0:
                opposite.append({'edge': list(key), 'faces': faces,
                                 'normal_dot': round(n1.dot(n2), 4)})
    return {
        'vertices': len(mesh.vertices), 'faces': len(mesh.polygons),
        'quads': sum(1 for p in mesh.polygons if len(p.vertices) == 4),
        'tris': sum(1 for p in mesh.polygons if len(p.vertices) == 3),
        'boundary_edges_1face': len(boundary),
        'loose_edges_0faces': len(loose),
        'non_manifold_edges_3plus_faces': len(nonmanifold),
        'opposite_normal_adjacent_pairs_dot_lt_0': len(opposite),
        'opposite_normal_strong_pairs_dot_lt_minus_0_5': sum(1 for o in opposite if o['normal_dot'] < -0.5),
        'opposite_normal_samples': opposite[:10],
        'boundary_loops_raw': sorted(loops, key=lambda l: -l['edges']),
    }


def main():
    report = {'run_id': RUN_ID, 'metric_definitions': METRIC_DEFINITIONS}
    assert ORIGINAL.is_file(), f'original missing: {ORIGINAL}'
    report['original_file'] = ORIGINAL.name
    report['original_sha256_before'] = sha256_file(ORIGINAL)
    report['original_size_bytes'] = ORIGINAL.stat().st_size
    if COPY.is_file() and sha256_file(COPY) != report['original_sha256_before']:
        # previous audit copy already saved with collection: keep it, but
        # re-derive from original into a fresh copy to stay reproducible
        backup = COPY.with_name(COPY.stem + '_prev.blend')
        if not backup.is_file():
            shutil.copy2(COPY, backup)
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
    report['frame'] = sc.frame_current

    body = bpy.data.objects['m_la01']
    arm = bpy.data.objects['m_la01_skeleton']
    garments = [(bpy.data.objects['GF_homem_roupa_sueter'], 'sueter'),
                (bpy.data.objects['GF_homem_roupa_calca'], 'calca')]
    airframes = [o for o in sc.objects if o.name.startswith(
        ('BP_wire_', 'BP_costura_', 'GF_homem_airframe'))]
    report['objects'] = {
        'body': body.name, 'rig': arm.name,
        'garments': [g.name for g, _ in garments],
        'airframes': sorted(o.name for o in airframes),
        'scene_object_count': len(sc.objects),
    }
    hashes_before = {o.name: mesh_hash(o) for o in [body] + [g for g, _ in garments]}

    # isolated audit collection (links only; geometry untouched)
    coll = bpy.data.collections.get('AUDIT_CYCLE0002_ISOLATED')
    if coll is None:
        coll = bpy.data.collections.new('AUDIT_CYCLE0002_ISOLATED')
        sc.collection.children.link(coll)
    for o in [body, arm] + [g for g, _ in garments] + airframes:
        if o.name not in coll.objects:
            coll.objects.link(o)
    report['audit_collection'] = coll.name
    report['audit_collection_objects'] = sorted(o.name for o in coll.objects)
    bpy.ops.wm.save_mainfile(filepath=str(COPY))
    report['test_copy_sha256_saved_with_collection'] = sha256_file(COPY)

    # scanner: rest-geometry signed distance (same pose definition as v72)
    body_bvh = BVHTree.FromPolygons(
        [tuple(v.co) for v in body.data.vertices],
        [tuple(p.vertices) for p in body.data.polygons])
    report['pose_definition'] = ('rest geometry, local coords (v72 distancia_rest); '
                                 'renders in neutral pose, action detached in copy only')
    report['pecas'] = {}
    for obj, kind in garments:
        solid = next((m for m in obj.modifiers if m.type == 'SOLIDIFY'), None)
        thickness_mm = round(solid.thickness * 1000, 4) if solid else 0.0
        samples, base_samples, no_corr = {}, {}, {}
        for v in obj.data.vertices:
            region = region_of(kind, v.co, arm.data.bones)
            loc, nrm, _idx, dist = body_bvh.find_nearest(v.co)
            if loc is None:
                no_corr[region] = no_corr.get(region, 0) + 1
                continue
            signed_mm = (dist if (v.co - loc).dot(nrm) >= 0 else -dist) * 1000
            inner_mm = signed_mm - thickness_mm / 2
            samples.setdefault(region, []).append(inner_mm)
            base_samples.setdefault(region, []).append(signed_mm)
            band_max = REGIONS[region][2]
            if dist > 0.10 or (v.normal.dot(nrm) <= 0 and inner_mm > band_max):
                no_corr[region] = no_corr.get(region, 0) + 1
        garment_bvh = BVHTree.FromPolygons(
            [tuple(v.co) for v in obj.data.vertices],
            [tuple(p.vertices) for p in obj.data.polygons])
        overlap_pairs = len(garment_bvh.overlap(body_bvh))
        topo = topology(obj)
        loops, missing = classify_boundary_loops(topo.pop('boundary_loops_raw'), kind)
        topo['boundary_loops'] = loops
        topo['boundary_intentional_edges'] = sum(l['edges'] for l in loops if l['intencional'])
        topo['boundary_accidental_edges'] = sum(l['edges'] for l in loops if not l['intencional'])
        topo['expected_openings_missing'] = missing
        # evaluated mesh (solidify applied by depsgraph) for UI-stat comparison
        dg = bpy.context.evaluated_depsgraph_get()
        ev = obj.evaluated_get(dg)
        ev_mesh = ev.to_mesh()
        ev_counts = {}
        for poly in ev_mesh.polygons:
            vs = list(poly.vertices)
            for a, b in zip(vs, vs[1:] + vs[:1]):
                key = tuple(sorted((a, b)))
                ev_counts[key] = ev_counts.get(key, 0) + 1
        topo['evaluated'] = {
            'vertices': len(ev_mesh.vertices), 'faces': len(ev_mesh.polygons),
            'boundary_edges_1face': sum(1 for c in ev_counts.values() if c == 1),
            'non_manifold_edges_3plus_faces': sum(1 for c in ev_counts.values() if c > 2),
            'note': 'UI mesh statistics may merge boundary into non-manifold count',
        }
        ev.to_mesh_clear()
        validation = validate_fitting(samples, thickness_mm)
        for region, stats in validation['regioes'].items():
            stats['sem_correspondencia'] = no_corr.get(region, 0)
            stats['base_surface'] = summarize(base_samples[region])
        all_inner = [x for xs in samples.values() for x in xs]
        report['pecas'][obj.name] = {
            'kind': kind,
            'modifiers': [{'name': m.name, 'type': m.type} for m in obj.modifiers],
            'solidify': ({'thickness_mm': thickness_mm, 'offset': solid.offset}
                         if solid else None),
            'espessura_tecido_mm': thickness_mm,
            'topologia': topo,
            'scanner': validation,
            'geral_folga_interna': summarize(all_inner),
            'intersecoes_faces_bvh_overlap': overlap_pairs,
            'sem_correspondencia_total': sum(no_corr.values()),
        }
        print('CYCLE0002_PECA', obj.name, 'boundary', topo['boundary_edges_1face'],
              'nonmanifold', topo['non_manifold_edges_3plus_faces'],
              'opposite', topo['opposite_normal_adjacent_pairs_dot_lt_0'],
              'overlap', overlap_pairs, flush=True)

    hashes_after = {o.name: mesh_hash(o) for o in [body] + [g for g, _ in garments]}
    report['geometry_hash_before'] = hashes_before
    report['geometry_hash_after'] = hashes_after
    report['geometry_unchanged'] = hashes_before == hashes_after
    report['original_sha256_after'] = sha256_file(ORIGINAL)
    report['original_preserved'] = (
        report['original_sha256_after'] == report['original_sha256_before'])

    # renders: neutral pose, isolated audit objects only (copy only, not saved)
    if arm.animation_data:
        arm.animation_data.action = None
    for pb in arm.pose.bones:
        pb.rotation_mode = 'XYZ'
        pb.rotation_euler = (0, 0, 0)
        pb.location = (0, 0, 0)
        pb.scale = (1, 1, 1)
    for name, deg in (('upperarm_L', -22), ('upperarm_R', 22)):
        if name in arm.pose.bones:
            arm.pose.bones[name].rotation_euler = (0, 0, math.radians(deg))
    for name in ('lowerarm_L', 'lowerarm_R'):
        if name in arm.pose.bones:
            arm.pose.bones[name].rotation_euler = (math.radians(8), 0, 0)
    audit_names = {o.name for o in coll.objects}
    for o in sc.objects:
        o.hide_render = o.name not in audit_names
    for o in airframes:
        o.hide_render = True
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
    sun_data = bpy.data.lights.new('AUDIT_sun', 'SUN')
    sun_data.energy = 3.0
    sun = bpy.data.objects.new('AUDIT_sun', sun_data)
    sc.collection.objects.link(sun)
    sun.rotation_euler = (math.radians(50), 0, math.radians(-30))
    cam_data = bpy.data.cameras.new('AUDIT_cam')
    cam = bpy.data.objects.new('AUDIT_cam', cam_data)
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
        b64 = base64.b64encode(path.read_bytes()).decode()
        (OUT / f'{name}.jpg.b64.txt').write_text(b64)
        print('CYCLE0002_RENDER', name, path.stat().st_size, flush=True)
        return {'file': path.name, 'bytes': path.stat().st_size,
                'sha256': sha256_file(path)}

    renders = {}
    renders['01-frontal'] = render('cycle0002-01-frontal', (0, 0, 0.92), (0, -1, 0), 2.05)
    renders['02-traseira'] = render('cycle0002-02-traseira', (0, 0, 0.92), (0, 1, 0), 2.05)
    renders['03-lateral'] = render('cycle0002-03-lateral', (0, 0, 0.92), (1, 0, 0), 2.05)
    renders['04-close-ombro-cava'] = render(
        'cycle0002-04-close-ombro-cava', (0.24, 0, 1.42), (0.4, -1, 0.15), 0.55, (640, 480))
    renders['05-close-cotovelo'] = render(
        'cycle0002-05-close-cotovelo', (0.40, 0, 1.34), (0.4, -1, 0), 0.42, (640, 480))
    renders['06-close-gancho'] = render(
        'cycle0002-06-close-gancho', (0, 0, 0.88), (0, -1, 0.1), 0.55, (640, 480))
    renders['07-close-joelho'] = render(
        'cycle0002-07-close-joelho', (0.13, 0, 0.52), (0.2, -1, 0), 0.45, (640, 480))
    for o in airframes:
        o.hide_render = False
    renders['08-frontal-airframes'] = render(
        'cycle0002-08-frontal-airframes', (0, 0, 0.92), (0, -1, 0), 2.05)
    report['renders'] = renders

    out_json = OUT / f'cycle0002-metrics-{RUN_ID}.json'
    out_json.write_text(json.dumps(report, indent=1, ensure_ascii=False, sort_keys=True))
    print('CYCLE0002_DONE', RUN_ID, out_json.name, flush=True)


main()
