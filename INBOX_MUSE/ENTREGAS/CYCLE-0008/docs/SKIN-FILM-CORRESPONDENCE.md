# Gate B — Skin-film/body correspondence: HOLD (correspondência estabelecida, uso não autorizado)

Cena/arquivo: cópia descartável `homem-human-v72-blueprint-fit_CYCLE0008_TESTCOPY.blend`
(a partir da cópia CYCLE-0007 salva `06cd4977…`; original `ed56f1f0…` intacto,
assert antes/depois). Objetos no arquivo (sem sufixo): corpo `m_la01`
(datablock `MBLab_human_male`, 17.996v/17.074f, parent `m_la01_skeleton`,
modifiers ARMATURE→`m_la01_skeleton`+corrective+subsurf+displace+collision),
guia `BODY_WIREFRAME_GUIDE` (datablock `MBLab_human_male.001`, coleção
`BodyScan_m_la01`, 276.437v/549.476e/273.184f, bbox 1,585×0,316×1,830 m,
hide_select/hide_render, WIRE, **sem modifiers**, sem shape keys, parent null,
`status=GUIDE_ONLY_NOT_ANATOMICAL_SCAN`, `source_object=m_la01`, Z_UP),
rig `m_la01_skeleton` (`MBLab_skeleton_base_fk`). Matrizes world identidade,
escala 1, origem comum, metros Z-up. Vertex groups: conjuntos idênticos
(66 grupos, mesmos nomes corpo e guia). **Sem correspondência vértice-a-vértice
estável** (guia subdividido; proximidade não é correspondência).

## Medição (3.005 amostras, passo 92; BVH superfície avaliada do corpo,
armature-only; signed excluindo unknown <5 mm de borda: 340 unknown;
corpo aberto/non-manifold → confiança signed reduzida, unsigned junto)
Guia como está (T-pose independente): neutro_T mediana signed **−0,121 mm**
(p5 −0,944, p95 +0,203) — sobre a pele no T. Em repouso/abaixado/elevado os
braços desalinham (mediana braço +208/+470/+559 mm): é pose, não offset.
Mapeamento teste (skinning analítico amostrado: pesos dos vertex-groups do
guia + bone matrices do mesmo rig; guia original intocado; avaliar armature
na malha completa de 276k crashou OOM no Mixar headless, medido/declarado):
mediana signed **−0,121 mm** em neutro_T/repouso/abaixado/elevado/cotovelo
(p5 ≈−0,94, p95 ≈+0,20, unsigned mediana 0,136 mm, min −5,091 mm no gancho).
Regional estável (cabeça −0,052, pernas ≈−0,20, tronco ≈−0,32, braços ≈−0,22 mm):
o guia é o corpo subdividido levemente **dentro** da pele (~0,1–0,3 mm), não
offset de roupa.

## Decisão
Correspondência de pose/rig **estabelecida**: mesmo rig/pesos/frame; adaptador
não-destrutivo proposto = avaliar guia com o mesmo armature (ou skinning
analítico) + offset normal declarado a partir da superfície mapeada.
Gate **HOLD** para uso em projeção Smart Cut/geração até o auditor aprovar o
adaptador e o offset (guia dentro da pele exige folga declarada, não uso cru).
Imagens: guia-so/overlay frontal-lateral-costas + heatmap signed-distance
(scatter ortográfico rotulado como medição; render Cycles do guia 276k e do
corpo crashou OOM/textura packed neste arquivo — NOT RUN declarado).
Hash de vértices do guia idêntico antes/depois; corpo intacto.
