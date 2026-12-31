# MWBS 3D Blueprint Engine — correção do wireframe (2026-12-30)

## Estado: HOLD (não READY)
O defeito dos anéis foi corrigido e provado em imagem, mas a validação
estrutural encontrou itens reais (abaixo) e o personagem segue HOLD de
qualidade (53/100 na v66). READY exige esses itens + vistoria aprovada.

## Causa raiz (auditada, não presumida)
- Brain consultado via `brain_session` (65.336 entradas): BLUEPRINT_ENGINE
  (`engine.py` — wireframe determinístico + QA pré-construção, kinds
  character/garment), V295/V296 garment_forge (extrusão por loops, malha
  única conectada), V111/V139 (vistoria/HOLD), `garment_wireframe_qa.json`
  (wireframe-first estrutural, colisão HOLD). GF315 = operador real
  `garment_forge.web_reconstruct_v315` (confirmado no Mixar headless,
  junto de body_profile/body_scan_guides/tshirt_prototype etc.).
- O airframe (`GF_homem_airframe_*`) é GUIA de construção: curvas de loops
  horizontais em rest/T-pose, parentadas ao armature **sem** modificador
  armature. Os passes v67/v68 (`passes_v67.py`/`passes_v68.py`) ligaram
  esses anéis no render laranja: por isso flutuavam ao lado dos braços
  (roupa deformada pelo rig, anéis parados em T-pose) e não tinham
  arestas longitudinais nem continuidade topológica. O wireframe da malha
  existia, mas grosso e sobre corpo translúcido, dominado pelos anéis.

## Correção no sistema existente (nada paralelo, nada apagado)
- Nova cena no PC: `homem-human-v70-blueprint.blend` a partir da v69
  (MBLab human_male `m_la01` já escolhido); v64–v69 intactas (listadas).
- Airframe/BODY_WIREFRAME_GUIDE/ZONE/KIT props preservados na cena,
  marcados `GUIA_PRESERVADO_FORA_DO_RENDER`, fora do render.
- Objetos `BP_wire_GF_homem_roupa_*`: cópia da malha real garment_forge
  (peça única, mangas/pernas na mesma malha, solidify 3,5 mm na peça
  original, folga declarada), subdivisão **simples** ×2 (quad flow
  preservado, superfície intacta, ~16× faces) + Wireframe modifier sobre
  as **arestas reais** densificadas, superfície clara + aresta escura,
  deformando com o rig (armature mantido).
- Objetos `BP_costura_*`: costuras reais = arestas de borda
  (gola/punhos/barras/cós) + fronteiras de material, com pesos do rig,
  fio vermelho sobre a superfície.
- Dados estruturais salvos na cena: custom props nos objetos BP +
  text block `BLUEPRINT_ENGINE_JSON` + `blueprint-v70/validacao.json` no PC
  (malha/topologia/dimensões/folgas/estado). Câmera ortográfica técnica
  `CamBlueprint` (ortho 2,02 m) salva na cena.
- Rota: Mixar GUI fechado (GPU) → Mixar headless Cycles CPU via Bridge
  `terminal_execute` (custo zero, sem ComfyUI/Blender/FreeCAD).
  Scripts: `scripts/blueprint_v70.py` + `scripts/blueprint_fix1.py`
  (também no PC). Regra para o pipeline de passes: **airframe nunca
  renderiza; wireframe = arestas reais da malha da roupa.**

## Painéis A–L (mesmo modelo, ortográficos; G perspectiva)
Folha: `folha-paineis-A-L.png`; individuais em `painel/`.
A referência oficial (3 imagens do Marcelo) · B rig · C animation
(frame 30 marcha) · D wireframe frontal · E lateral · F traseiro ·
G 3D · H clay · I normals · J depth · K diffuse · L final.
Antes/depois: `antes-depois-wireframe.png`.

## Validação (painel/validacao.json)
| Peça | verts/faces | comp. | desconect. | degener. | quads | não-manifold | normais opostas | folga média |
|---|---|---|---|---|---|---|---|---|
| Suéter | 1096/1030 | 1 | 0 | 0 | 1030 | 0 | **43** | 31,9 mm |
| Calça | 1390/1320 | 1 | 0 | 0 | 1318 (+2 tris) | 0 | 0 | 38,5 mm |
- Espessura solidify 3,5 mm; bordas abertas = aberturas reais
  (gola/punhos/barra/cós/barras da calça): 136/144 arestas.
- Amostra de verts dentro do corpo (BVH, malha avaliada com solidify):
  suéter 52/731, calça 51/927 — inclui casca interna do solidify e
  regiões de axila/entrepernas; tratar como interseção a corrigir, não
  como número limpo. Folga mínima 0,1 mm = contato.
- Corpo 1,857 m; suéter bbox 1,11×0,35×0,68 m; calça 0,55×0,65×1,03 m.
- Consistência multivista: D/E/F do mesmo objeto/câmera ortográfica,
  grade contínua nas três vistas (imagem aberta e conferida).
- Estados: **HOLD** (normais opostas no suéter = dobras da junção da
  manga; verts dentro do corpo; qualidade do personagem). WARNING/READY
  não declarados. BLOCKED não se aplica (pipeline executou).

## Autocrítica visual (imagens abertas)
- Corrigido: anéis flutuantes sumiram; grade densa bidirecional acompanha
  tronco/mangas/pernas nas 3 vistas, costura da barra legível. Primeira
  versão saiu fina demais e F escuro → fix1 engrossou aresta (1,5 mm),
  luz traseira e B rig sem corpo opaco; reaberto e conferido.
- Restante (personagem, não blueprint): ombreiras, pele vazando na manga
  e panturrilha traseira (manchas marrons em D/F), sola laje, cabelo sem
  risca, suéter boxy, lateral com pernas em passada (frame 156 do kit não
  é neutro lateral), B sem sticks de pelvis/ombros (bones curtos),
  G pequeno no quadro. Nada disso foi maquiado.
- Ecossistema sem uso: geração Mixar paga (sem quote/aprovação — correto
  não usar), Flow/Nano Banana (referência já dada), inspect_* do MCP
  (GUI fechado; validação feita por BVH/topologia no headless).
