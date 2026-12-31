import bpy, json, os
PC='<PC_HOME>/MWBS-VIDEO-STUDIO/01_PROJETOS/TREINAMENTO_3D_RODADA_01'
bpy.ops.wm.open_mainfile(filepath=PC+'/homem-human-v71-blueprint-fit.blend')
for name in ('GF_homem_roupa_sueter','GF_homem_roupa_calca'):
    me=bpy.data.objects[name].data
    edge_faces={}
    for p in me.polygons:
        vs=list(p.vertices)
        for a,b in zip(vs,vs[1:]+vs[:1]):
            edge_faces.setdefault(tuple(sorted((a,b))),[]).append(p.index)
    boundary=[e for e,f in edge_faces.items() if len(f)==1]
    adj={}
    for a,b in boundary:
        adj.setdefault(a,[]).append(b); adj.setdefault(b,[]).append(a)
    seen=set(); loops=[]
    for i in adj:
        if i in seen: continue
        stack=[i]; comp=[]
        while stack:
            j=stack.pop()
            if j in seen: continue
            seen.add(j); comp.append(j); stack.extend(adj[j])
        pts=[me.vertices[v].co for v in comp]
        loops.append({'n':len(comp),'centro':[round(sum(p[k] for p in pts)/len(pts),3) for k in range(3)],
                      'bbox_min':[round(min(p[k] for p in pts),3) for k in range(3)],
                      'bbox_max':[round(max(p[k] for p in pts),3) for k in range(3)]})
    opposed=[]
    for e,fs in edge_faces.items():
        if len(fs)==2 and me.polygons[fs[0]].normal.dot(me.polygons[fs[1]].normal)<-0.5:
            c=(me.vertices[e[0]].co+me.vertices[e[1]].co)/2
            opposed.append([round(v,3) for v in c])
    long_edges=sorted(((me.vertices[e[0]].co-me.vertices[e[1]].co).length,e) for e in edge_faces)[-12:]
    print(name,'loops',json.dumps(sorted(loops,key=lambda x:-x['n'])))
    print(name,'opposed_centros',json.dumps(opposed))
    print(name,'arestas_longas_mm',json.dumps([(round(d*1000,1),e) for d,e in long_edges]))
print('TEAR_PROBE_OK')
