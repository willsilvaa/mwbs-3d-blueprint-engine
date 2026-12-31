# MWBS Blueprint Engine — fit anatomico v71 (modulo comum)
# Corrige a construcao real: projecao por regiao para a superficie
# anatomica do corpo humano m_la01, folga configuravel por regiao,
# espessura separada da folga, pesos retransferidos do corpo humano.
import bpy, math, json, os, statistics
from mathutils import Vector, Matrix, kdtree
from mathutils.bvhtree import BVHTree

PC = '<PC_HOME>/MWBS-VIDEO-STUDIO/01_PROJETOS/TREINAMENTO_3D_RODADA_01'
OUT = PC + '/blueprint-fit-v71'
THICKNESS = 0.0035  # solidify; superficie base = meio do tecido

# faixa-alvo da superficie INTERNA (mm): (min, alvo, max)
REGIONS = {
    'gola_pescoco': (6, 10, 16), 'ombro': (10, 16, 26),
    'peito': (12, 19, 30), 'costas': (12, 19, 30),
    'abdomen': (12, 19, 30), 'barra_sueter': (12, 19, 30),
    'braco_superior': (10, 16, 26), 'cotovelo': (9, 15, 24),
    'antebraco': (8, 13, 22), 'punho': (6, 10, 16),
    'cintura_cos': (11, 17, 27), 'quadril': (12, 19, 30),
    'gancho': (8, 14, 24), 'coxa': (12, 19, 30),
    'joelho': (11, 17, 27), 'panturrilha': (12, 19, 30),
    'tornozelo_barra': (12, 19, 30),
}
# grupos do corpo candidatos por regiao (correspondencia anatomica)
CANDIDATES = {
    'gola_pescoco': {'neck', 'spine03', 'clavicle_L', 'clavicle_R'},
    'ombro': {'clavicle_L', 'clavicle_R', 'spine03'},
    'peito': {'spine03', 'spine02', 'clavicle_L', 'clavicle_R'},
    'costas': {'spine03', 'spine02', 'spine01', 'pelvis'},
    'abdomen': {'spine02', 'spine01', 'pelvis'},
    'barra_sueter': {'spine01', 'pelvis', 'spine02'},
    'braco_superior': {'upperarm_L', 'upperarm_R', 'upperarm_twist_L',
                       'upperarm_twist_R'},
    'cotovelo': {'upperarm_L', 'upperarm_R', 'lowerarm_L', 'lowerarm_R',
                 'upperarm_twist_L', 'upperarm_twist_R',
                 'lowerarm_twist_L', 'lowerarm_twist_R'},
    'antebraco': {'lowerarm_L', 'lowerarm_R', 'lowerarm_twist_L',
                  'lowerarm_twist_R'},
    'punho': {'lowerarm_L', 'lowerarm_R', 'lowerarm_twist_L',
              'lowerarm_twist_R', 'hand_L', 'hand_R'},
    'cintura_cos': {'pelvis', 'spine01', 'spine02'},
    'quadril': {'pelvis', 'spine01', 'thigh_L', 'thigh_R',
                'thigh_twist_L', 'thigh_twist_R'},
    'gancho': {'pelvis', 'thigh_L', 'thigh_R', 'thigh_twist_L', 'thigh_twist_R'},
    'coxa': {'thigh_L', 'thigh_R', 'thigh_twist_L', 'thigh_twist_R', 'pelvis'},
    'joelho': {'thigh_L', 'thigh_R', 'calf_L', 'calf_R',
               'thigh_twist_L', 'thigh_twist_R', 'calf_twist_L', 'calf_twist_R'},
    'panturrilha': {'calf_L', 'calf_R', 'calf_twist_L', 'calf_twist_R'},
    'tornozelo_barra': {'calf_L', 'calf_R', 'calf_twist_L', 'calf_twist_R',
                        'foot_L', 'foot_R'},
}
SWEATER_GROUPS = {'pelvis', 'spine01', 'spine02', 'spine03', 'neck',
                  'clavicle_L', 'clavicle_R', 'upperarm_L', 'upperarm_R',
                  'upperarm_twist_L', 'upperarm_twist_R', 'lowerarm_L',
                  'lowerarm_R', 'lowerarm_twist_L', 'lowerarm_twist_R'}
PANTS_GROUPS = {'pelvis', 'spine01', 'spine02', 'thigh_L', 'thigh_R',
                'thigh_twist_L', 'thigh_twist_R', 'calf_L', 'calf_R',
                'calf_twist_L', 'calf_twist_R'}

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
    # calca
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

def dominant_groups(obj):
    out = []
    for v in obj.data.vertices:
        if v.groups:
            g = max(v.groups, key=lambda x: x.weight)
            out.append(obj.vertex_groups[g.group].name)
        else:
            out.append('')
    return out

def body_region_bvhs(body):
    dom = dominant_groups(body)
    verts = [v.co.copy() for v in body.data.vertices]
    bvhs = {}
    for region, cand in CANDIDATES.items():
        faces = []
        for poly in body.data.polygons:
            hits = sum(1 for vi in poly.vertices if dom[vi] in cand)
            if hits >= 2:
                faces.append(tuple(poly.vertices))
        bvhs[region] = BVHTree.FromPolygons([tuple(v) for v in verts], faces)
    full = BVHTree.FromPolygons([tuple(v) for v in verts],
                                 [tuple(p.vertices) for p in body.data.polygons])
    return bvhs, full

def signed_dist(bvh, p):
    loc, nrm, idx, d = bvh.find_nearest(p)
    if loc is None:
        return None, None, None
    return (d if (p - loc).dot(nrm) >= 0 else -d), loc, nrm

def adjacency(mesh):
    adj = [set() for _ in mesh.vertices]
    for e in mesh.edges:
        a, b = e.vertices
        adj[a].add(b); adj[b].add(a)
    return adj

def boundary_verts(mesh):
    counts = {}
    for poly in mesh.polygons:
        vs = list(poly.vertices)
        for a, b in zip(vs, vs[1:] + vs[:1]):
            key = tuple(sorted((a, b)))
            counts[key] = counts.get(key, 0) + 1
    return {v for e, c in counts.items() if c == 1 for v in e}

def fit_garment(obj, kind, body, arm, bvhs, full_bvh, iterations=6):
    bones = arm.data.bones
    regions = [region_of(kind, v.co, bones) for v in obj.data.vertices]
    adj = adjacency(obj.data)
    bnd = boundary_verts(obj.data)
    pos = [v.co.copy() for v in obj.data.vertices]
    history = []
    for it in range(iterations):
        targets = []
        for i, p in enumerate(pos):
            region = regions[i]
            lo, alvo, hi = REGIONS[region]
            d, loc, nrm = signed_dist(bvhs[region], p)
            if loc is None:
                targets.append(p.copy()); continue
            # alvo da superficie base = folga interna alvo + meia espessura
            want = alvo / 1000.0 + THICKNESS / 2
            target = loc + nrm * want
            # nao colapsar aberturas (gola/punho/barras): manter parte da forma
            blend = 0.62 if i in bnd else 0.78
            if region in ('gola_pescoco', 'punho', 'tornozelo_barra'):
                blend = min(blend, 0.55)
            disp = (target - p) * blend
            if disp.length > 0.060:
                disp = disp.normalized() * 0.060
            targets.append(p + disp)
        # suavizacao topologica do campo de deslocamento (sem copiar relevo)
        smooth = []
        for i, p in enumerate(pos):
            if adj[i]:
                avg = sum((targets[j] for j in adj[i]), Vector()) / len(adj[i])
                smooth.append(targets[i].lerp(avg, 0.38))
            else:
                smooth.append(targets[i])
        pos = smooth
        ds = [signed_dist(full_bvh, p)[0] for p in pos]
        history.append({'iteracao': it + 1,
                        'mediana_mm': round(statistics.median(ds) * 1000, 2),
                        'dentro': sum(1 for d in ds if d < THICKNESS / 2)})
    # reparo da juncao manga/tronco (dobras/normais opostas provadas)
    if kind == 'sueter':
        root = [i for i, p in enumerate(pos)
                if 0.165 < abs(p.x) < 0.36 and 1.32 < p.z < 1.58]
        for _ in range(10):
            new = list(pos)
            for i in root:
                avg = sum((pos[j] for j in adj[i]), Vector()) / len(adj[i])
                p = pos[i].lerp(avg, 0.42)
                d, loc, nrm = signed_dist(bvhs['braco_superior'], p)
                if loc is not None:
                    target = loc + nrm * (0.018 + THICKNESS / 2)
                    p = p.lerp(target, 0.30)
                new[i] = p
            pos = new
    # vertice outlier da costura da manga vai p/ centroide dos vizinhos proximos
    if kind == 'sueter':
        for i, p in enumerate(list(pos)):
            if 0.14 < abs(p.x) < 0.40 and 1.30 < p.z < 1.60:
                near = [pos[j] for j in adj[i] if (pos[j] - p).length < 0.070]
                far = [j for j in adj[i] if (pos[j] - p).length >= 0.070]
                if far and near:
                    pos[i] = sum(near, Vector()) / len(near)
    # anti-espinho: vertice muito longe da media dos vizinhos volta p/ ela
    for _ in range(6):
        fixed = 0
        new = []
        for i, p in enumerate(pos):
            if adj[i]:
                avg = sum((pos[j] for j in adj[i]), Vector()) / len(adj[i])
                if (p - avg).length > 0.030:
                    p = p.lerp(avg, 0.75); fixed += 1
            new.append(p)
        pos = new
        if not fixed:
            break
    # resolucao de colisao: superficie interna nunca dentro da pele
    for _ in range(4):
        moved = 0
        new = []
        for i, p in enumerate(pos):
            d, loc, nrm = signed_dist(full_bvh, p)
            inner = d - THICKNESS / 2
            if inner < 0.005:
                p = loc + nrm * (0.007 + THICKNESS / 2)
                moved += 1
            new.append(p)
        pos = []
        for i, p in enumerate(new):
            if adj[i]:
                avg = sum((new[j] for j in adj[i]), Vector()) / len(adj[i])
                pos.append(p.lerp(avg, 0.08))
            else:
                pos.append(p)
        if not moved:
            break
    for v, p in zip(obj.data.vertices, pos):
        v.co = p
    obj.data.update()
    # normais consistentes
    import bmesh
    bm = bmesh.new(); bm.from_mesh(obj.data)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    bm.to_mesh(obj.data); bm.free(); obj.data.update()
    return regions, history

def retransfer_weights(obj, kind, body):
    allowed = SWEATER_GROUPS if kind == 'sueter' else PANTS_GROUPS
    kd = kdtree.KDTree(len(body.data.vertices))
    for i, v in enumerate(body.data.vertices):
        kd.insert(v.co, i)
    kd.balance()
    # limpa grupos antigos (pesos do corpo anime) e recria do corpo humano
    while obj.vertex_groups:
        obj.vertex_groups.remove(obj.vertex_groups[0])
    raw = []
    for v in obj.data.vertices:
        acc = {}
        for co, idx, dist in kd.find_n(v.co, 10):
            w = 1.0 / max(dist, 0.004) ** 2
            for g in body.data.vertices[idx].groups:
                name = body.vertex_groups[g.group].name
                if name == 'head':
                    name = 'neck'
                name = name.replace('upperarm_twist_', 'upperarm_').replace(
                    'lowerarm_twist_', 'lowerarm_').replace(
                    'thigh_twist_', 'thigh_').replace('calf_twist_', 'calf_')
                if name not in allowed:
                    continue
                if v.co.x < -0.03 and name.endswith('_L'):
                    continue
                if v.co.x > 0.03 and name.endswith('_R'):
                    continue
                acc[name] = acc.get(name, 0.0) + w * g.weight
        if not acc:
            acc = {'spine02' if kind == 'sueter' else 'pelvis': 1.0}
        total = sum(acc.values())
        raw.append({k: w / total for k, w in acc.items()})
    adj = adjacency(obj.data)
    for _ in range(16):
        smoothed = []
        for i, acc in enumerate(raw):
            out = dict(acc)
            if adj[i]:
                for name in set().union(*[raw[j] for j in adj[i]]):
                    avg = sum(raw[j].get(name, 0.0) for j in adj[i]) / len(adj[i])
                    out[name] = out.get(name, 0.0) * 0.45 + avg * 0.55
            total = sum(out.values())
            smoothed.append({k: w / total for k, w in out.items() if w / total > 0.003})
        raw = smoothed
    created = {}
    for v, acc in zip(obj.data.vertices, raw):
        top = sorted(acc.items(), key=lambda x: -x[1])[:4]
        total = sum(w for _, w in top)
        for name, w in top:
            if name not in created:
                created[name] = obj.vertex_groups.new(name=name)
            created[name].add([v.index], w / total, 'REPLACE')
    return sorted(created)

def region_stats(obj, kind, arm, full_bvh):
    """Distancia da superficie INTERNA (base - meia espessura), mm."""
    bones = arm.data.bones
    per = {}
    for v in obj.data.vertices:
        region = region_of(kind, v.co, bones)
        d, loc, nrm = signed_dist(full_bvh, v.co)
        if d is None:
            continue
        per.setdefault(region, []).append((d - THICKNESS / 2) * 1000)
    out = {}
    for region, ds in sorted(per.items()):
        lo, alvo, hi = REGIONS[region]
        ds_sorted = sorted(ds)
        out[region] = {
            'n': len(ds), 'faixa_alvo_mm': [lo, alvo, hi],
            'min_mm': round(ds_sorted[0], 2),
            'media_mm': round(statistics.mean(ds), 2),
            'mediana_mm': round(statistics.median(ds), 2),
            'max_mm': round(ds_sorted[-1], 2),
            'pct_na_faixa': round(100 * sum(1 for d in ds if lo <= d <= hi) / len(ds), 1),
            'pct_intersecao': round(100 * sum(1 for d in ds if d < 0) / len(ds), 2),
            'intersecoes': sum(1 for d in ds if d < 0),
        }
    all_ds = [d for ds in per.values() for d in ds]
    out['_geral'] = {
        'n': len(all_ds), 'min_mm': round(min(all_ds), 2),
        'media_mm': round(statistics.mean(all_ds), 2),
        'mediana_mm': round(statistics.median(all_ds), 2),
        'max_mm': round(max(all_ds), 2),
        'intersecoes': sum(1 for d in all_ds if d < 0),
    }
    return out

def topology_stats(obj):
    me = obj.data
    parent = list(range(len(me.vertices)))
    def find(x):
        while parent[x] != x:
            parent[x] = parent[parent[x]]; x = parent[x]
        return x
    deg = {}
    for e in me.edges:
        a, b = find(e.vertices[0]), find(e.vertices[1])
        if a != b:
            parent[a] = b
        for v in e.vertices:
            deg[v] = deg.get(v, 0) + 1
    edge_faces = {}
    for poly in me.polygons:
        vs = list(poly.vertices)
        for a, b in zip(vs, vs[1:] + vs[:1]):
            edge_faces.setdefault(tuple(sorted((a, b))), []).append(poly.index)
    me.calc_loop_triangles()
    opposed = sum(1 for fs in edge_faces.values() if len(fs) == 2 and
                  me.polygons[fs[0]].normal.dot(me.polygons[fs[1]].normal) < -0.5)
    return {'verts': len(me.vertices), 'faces': len(me.polygons),
            'componentes': len({find(i) for i in range(len(me.vertices)) if deg.get(i)}),
            'verts_desconectados': sum(1 for i in range(len(me.vertices)) if not deg.get(i)),
            'faces_degeneradas': sum(1 for p in me.polygons if p.area < 1e-9),
            'quads': sum(1 for p in me.polygons if len(p.vertices) == 4),
            'nao_manifold': sum(1 for f in edge_faces.values() if len(f) > 2),
            'normais_opostas_vizinhos': opposed,
            'arestas_borda_aberta': sum(1 for f in edge_faces.values() if len(f) == 1)}

def neutral_pose(arm):
    for pb in arm.pose.bones:
        pb.rotation_mode = 'XYZ'
        pb.rotation_euler = (0, 0, 0)
        pb.location = (0, 0, 0)
        pb.scale = (1, 1, 1)
    base = {'upperarm_L': (0, 0, -22), 'upperarm_R': (0, 0, 22),
            'lowerarm_L': (8, 0, 0), 'lowerarm_R': (8, 0, 0)}
    for name, e in base.items():
        if name in arm.pose.bones:
            arm.pose.bones[name].rotation_euler = tuple(math.radians(v) for v in e)
    bpy.context.view_layer.update()

def mat(name, color, rough=0.9, emit=0.0, alpha=1.0):
    m = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree; nt.nodes.clear()
    out = nt.nodes.new('ShaderNodeOutputMaterial')
    bs = nt.nodes.new('ShaderNodeBsdfPrincipled')
    bs.inputs['Base Color'].default_value = (*color, 1)
    bs.inputs['Roughness'].default_value = rough
    bs.inputs['Alpha'].default_value = alpha
    if emit > 0:
        bs.inputs['Emission Color'].default_value = (*color, 1)
        bs.inputs['Emission Strength'].default_value = emit
    nt.links.new(bs.outputs[0], out.inputs[0])
    if alpha < 1:
        try:
            m.surface_render_method = 'DITHERED'
        except Exception:
            pass
    return m
