# Probe3: onde estao os overlaps restantes e a topologia da cava.
import bpy, math, json, os, statistics
from collections import Counter
PC = '<PC_HOME>/MWBS-VIDEO-STUDIO/01_PROJETOS/TREINAMENTO_3D_RODADA_01'
exec(open(PC + '/fit_v72_common.py').read())
bpy.ops.wm.open_mainfile(filepath=PC + '/homem-human-v71-blueprint-fit.blend')
sc = bpy.context.scene
body = bpy.data.objects['m_la01']; arm = bpy.data.objects['m_la01_skeleton']
sweater = bpy.data.objects['GF_homem_roupa_sueter']
pants = bpy.data.objects['GF_homem_roupa_calca']
for o in sc.objects:
    for ps in getattr(o, 'particle_systems', []):
        try: ps.use_hair_dynamics = False
        except Exception: pass
if arm.animation_data: arm.animation_data.action = None
for o in (body, sweater, pants, arm):
    print('TRANSFORM', o.name, 'parent', o.parent.name if o.parent else None,
          'loc', tuple(round(v,3) for v in o.location),
          'scale', tuple(round(v,3) for v in o.scale))
def eval_mesh(o):
    dg = bpy.context.evaluated_depsgraph_get()
    eo = o.evaluated_get(dg); me = eo.to_mesh(); me.calc_loop_triangles()
    vs = [eo.matrix_world @ v.co for v in me.vertices]
    tris = [tuple(t.vertices) for t in me.loop_triangles]
    eo.to_mesh_clear(); return vs, tris
neutral_pose(arm)
bvs, btris = eval_mesh(body)
print('CORPO_AVALIADO verts', len(bvs), 'tris', len(btris))
bbvh = BVHTree.FromPolygons([tuple(v) for v in bvs], btris)
for o in (sweater, pants):
    vs, tris = eval_mesh(o)
    gbvh = BVHTree.FromPolygons([tuple(v) for v in vs], tris)
    pairs = gbvh.overlap(bbvh)
    print('OVERLAP_NEUTRA', o.name, 'pares', len(pairs), 'verts', len(vs))
    cents = []
    for gi, bi in pairs:
        c = sum((vs[i] for i in tris[gi]), Vector()) / 3
        cents.append(c)
    if cents:
        buckets = Counter((round(c.x/0.1), round(c.y/0.1), round(c.z/0.1)) for c in cents)
        print(' CLUSTERS (x,y,z)*0.1 top12', buckets.most_common(12))
        gtris = Counter(gi for gi, bi in pairs)
        print(' TRIS_ROUPA_distintos', len(gtris), 'top', gtris.most_common(10))
        for gi, n in gtris.most_common(6):
            c = sum((vs[i] for i in tris[gi]), Vector()) / 3
            print('  TRI', gi, 'n', n, 'verts', tris[gi],
                  'centro', tuple(round(v,3) for v in c))
    ds = [(signed_dist(bbvh, p)[0], i, p) for i, p in enumerate(vs)]
    ds.sort(key=lambda t: t[0])
    print(' MAIS_DENTRO', [(round(d*1000,1), i, tuple(round(v,3) for v in p)) for d, i, p in ds[:12]])
# topologia sueter: blocos de indices, arestas longas, faces opostas detalhadas
me = sweater.data
for start in range(0, len(me.vertices), 100):
    block = [v.co for v in me.vertices[start:start+100]]
    print('BLOCO', start, 'x', round(min(p.x for p in block),2), round(max(p.x for p in block),2),
          'y', round(min(p.y for p in block),2), round(max(p.y for p in block),2),
          'z', round(min(p.z for p in block),2), round(max(p.z for p in block),2))
edges = sorted(((me.vertices[e.vertices[0]].co-me.vertices[e.vertices[1]].co).length,
                e.vertices[0], e.vertices[1]) for e in me.edges)
print('ARESTAS_MENORES', [(round(d*1000,1), a, b) for d, a, b in edges[:8]])
print('ARESTAS_MAIORES', [(round(d*1000,1), a, b) for d, a, b in edges[-12:]])
ef = {}
for poly in me.polygons:
    vs = list(poly.vertices)
    for a, b in zip(vs, vs[1:] + vs[:1]):
        ef.setdefault(tuple(sorted((a,b))), []).append(poly.index)
for e, fs in ef.items():
    if len(fs) == 2 and me.polygons[fs[0]].normal.dot(me.polygons[fs[1]].normal) < -0.5:
        print('OPOSTA aresta', e, 'faces', fs)
        for fi in fs:
            p = me.polygons[fi]
            print(' FACE', fi, list(p.vertices),
                  [tuple(round(v,3) for v in me.vertices[i].co) for i in p.vertices],
                  'normal', tuple(round(v,2) for v in p.normal), 'area_mm2', round(p.area*1e6,1))
# vizinhanca dos vertices da aba
adj = adjacency(me)
for vi in (898, 905, 906, 907, 913, 914, 924, 925, 930, 931, 934, 935):
    v = me.vertices[vi]
    print('VERT', vi, tuple(round(c,3) for c in v.co), 'vizinhos', sorted(adj[vi]),
          'grupos', [(me.vertex_groups[g.group].name if False else sweater.vertex_groups[g.group].name,
                      round(g.weight,2)) for g in v.groups])
# loops de borda
bnd_edges = [e for e, fs in ef.items() if len(fs) == 1]
print('BORDA arestas', len(bnd_edges))
print('PROBE_OK')
