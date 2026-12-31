import bpy,json,sys
sys.path.insert(0,'<PC_HOME>/MWBS-VIDEO-STUDIO/01_PROJETOS/TREINAMENTO_3D_RODADA_01')
from fit_v71_common import neutral_pose
PC='<PC_HOME>/MWBS-VIDEO-STUDIO/01_PROJETOS/TREINAMENTO_3D_RODADA_01'
bpy.ops.wm.open_mainfile(filepath=PC+'/homem-human-v71-blueprint-fit.blend')
arm=bpy.data.objects['m_la01_skeleton']; neutral_pose(arm)
dg=bpy.context.evaluated_depsgraph_get()
o=bpy.data.objects['GF_homem_roupa_sueter']; ev=o.evaluated_get(dg); me=ev.to_mesh()
rows=[]
for e in me.edges:
    a,b=e.vertices; d=(me.vertices[a].co-me.vertices[b].co).length
    rows.append((round(d*1000,1),a,b,[round(x,3) for x in me.vertices[a].co],[round(x,3) for x in me.vertices[b].co]))
print('ARESTAS_AVALIADAS',json.dumps(sorted(rows,reverse=True)[:15]))
for idx in sorted({r[1] for r in sorted(rows,reverse=True)[:8]}|{r[2] for r in sorted(rows,reverse=True)[:8]}):
    v=o.data.vertices[idx]
    print('VERT',idx,[round(x,3) for x in v.co],[(o.vertex_groups[g.group].name,round(g.weight,3)) for g in v.groups])
print('EVAL_PROBE_OK')
