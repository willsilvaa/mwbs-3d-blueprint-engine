# MWBS Blueprint Engine — Cava/manga reconstruída + colisão em pose (v72)
**Estado: HOLD** — aba triangular removida, vértices dentro quase zerados nas poses G principais e calça muito melhor, mas restam overlaps tri-tri no suéter (faces grandes cruzando o ombro), abertura residual no topo do ombro direito e 24 normais opostas. Não é READY.

## Pre-flight / plano / Brain
- `visao.py --peca "cava manga colisão pose roupa personagem"` executado e painel lido inteiro (`visao-preflight.txt`): Bridge conectado v0.3.1, Brain ativo 65.336 entradas, Mixar GUI fechado → Mixar headless via Bridge/MCP, custo zero, sem ComfyUI/Blender/FreeCAD, nada para Zora.
- Plano registrado antes de construir em `PLANO-FIT-V72.md`.
- Brain/garment_forge via `brain_session`: V294 (BVH/pesos por região/QA poses), V296 (manga na mesma malha, 1 componente), V298 (Armature→Cloth→Subsurf→Solidify, colisor thickness_outer 3mm, cloth quality7/mass.18/tension12/compression12/shear5/bend.45, gap 4mm, pin suporte, bake, BVH 0 overlaps). Buscas "cloth collision garment"/"cava manga" vazias declaradas.

## Causa raiz provada nos probes
1. A "aba" não era só dobra: a manga direita nasce sem os anéis de capa de ombro que a esquerda tem; anel0 (centro -0.240,1.471, raio 70,6mm) longe do furo do torso (centro -0.212,1.459, raio 83,1mm), faces-ponte de até ~120mm dobradas (7 normais opostas, todas na raiz direita), deltóide exposto já em repouso (renders probe9/11/12).
2. Overlaps mesmo em repouso (920 pares, 0 vértices dentro): faces grandes da transição cruzam a convexidade do ombro (vértices 1–12mm fora, plano da face atravessa a pele). Corpo avaliado tem 276.437 verts/546.368 tris (Subsurf2 + Displace 10mm), o que infla a contagem de pares por face da roupa.
3. Pose "braco_elevado" da v71 estava com sinal invertido: punho z 0,946 (braços abaixados junto ao corpo). Elevação real (sinal inverso) punho z 1,812. G v72 usa elevação real e mantém `braco_abaixado_v71` como pose extra comparável.
4. Pesos v71 suavizados demais divergiam da pele sob a roupa nas juntas.

## Método (sistema existente, sem paralelo, nada apagado)
- Cópias `*_v71_preservado` ocultas na cena; v71 intacta no PC; nova `homem-human-v72-blueprint-fit.blend`.
- Cava/manga direita reconstruída proceduralmente na mesma malha (1 componente): anéis 0–4 recolocados no eixo do braço (centro na articulação→anel5, raio 84mm→58,5mm, ângulos do anel5), projeção de folga 14mm contra a pele avaliada (BVH), subdivisão das arestas da transição (277 arestas), fairing+folga 13mm, anti-espinho.
- Calça: reparo local gancho/panturrilha direita (normais opostas 5→2).
- Pesos retransferidos casados com a pele: KDTree 6 vizinhos, suavização topológica 2, top-6 (suéter twist mapeado p/ osso principal; calça twist mantido — medido melhor).
- Stack reordenado Armature→Solidify 3,5mm→WeightedNormal (espessura por último, padrão V298).
- **Colisão em pose:** shape keys corretivos por pose (braço elevado, cotovelo, joelho, agachamento) calculados empurrando a superfície p/ fora da pele na pose (vértices + centroides de face, folga 8mm, deslocamento clamp 28mm), convertidos ao repouso por inversa LBS e **dirigidos por ângulo articular** (0 na neutra, 1 na pose-alvo; marcha/corrida recebem valor parcial automático — registrado no JSON).
- Candidatos testados e rejeitados por medição: Shrinkwrap OUTSIDE_SURFACE/ABOVE_SURFACE (colapsou o fit, mediana ~4,5mm, overlaps piores); Cloth V298 com pin 0,25/0,85 e bake de sequência 157 frames (suéter 776–1542 overlaps, não resolveu a cava; calça joelho 0 com pin 0,85); espelho+fairing, Taubin, re-bridge de ponte, pesos p/ torso na cava (todos medidos nos probes 4–13, logs/scripts em `scripts/`).
- Wireframe/costuras Blueprint regenerados das arestas reais; dados em `BLUEPRINT_FIT_V72_JSON`.

## Testes G antes/depois (overlaps tri-tri / vértices dentro / mín mm)
Antes = v71 (JSON v71; braço elevado real medido no probe: suéter 1424/28/-20,6, calça 0/0/7,69).

| Pose | Suéter antes | Suéter v72 | Calça antes | Calça v72 |
|---|---|---|---|---|
| neutra | 1157 / 15 / -7,8 | **877 / 0 / +1,9** | 0 / 0 / 7,69 | 0 / 0 / 5,84 |
| braço elevado (real) | 1424 / 28 / -20,6 | **856 / 2 / -1,62** | 0 / 0 | 0 / 0 |
| cotovelo | 3181 / 103 / -27,8 | **1057 / 5 / -51,45*** | 0 / 0 | 0 / 0 |
| joelho | 1157 / 15 | 915 / 6 / -9,23 | 1616 / 90 / -23,2 | **56 / 1 / -16,38** |
| agachamento | 1195 / 21 / -10,2 | 904 / 4 / -7,98 | 3197 / 184 / -21,8 | **105 / 5 / -9,22** |
| marcha f30 | 1821 / 26 / -8,6 | **877 / 1 / -23,01*** | 1538 / 110 / -25,1 | **0 / 0 / +4,38** |
| corrida f60 | 1930 / 54 / -13,9 | 1116 / 1 / -38,02* | 2113 / 175 / -35,0 | **302 / 22 / -14,94** |
| braço abaixado (pose v71) | 5666 / 178 / -23,5 | 4678 / 207 / -22,07 | 2250 / 45 | 2250 / 45 (sem ganho) |

\* mín muito negativo com 1–5 vértices dentro = vértice isolado profundo (corretivo/inversa LBS), defeito declarado.

## Repouso / topologia / diagnóstico
- Suéter rest: mediana interna 14,9→12,17mm, mín 2,37→5,65mm, 0 interseções; 1387 verts/1328 faces, 1 componente, 0 degeneradas/não-manifold, **24 normais opostas** (subdivisão da transição — piorou vs 7).
- Calça rest: mediana 18,1→18,24mm, mín 6,03→7,53mm, 0 interseções; 1390/1320, 1 componente, 2 normais opostas.
- Diagnóstico verde/amarelo/vermelho/azul frente/lateral/traseira/3D antes/depois + wireframe em `diagnostico/folha-wire-diag.jpg`; painéis B–L mesma geometria em `folha-paineis-B-L-fit.jpg`; folha G em `folha-testes-G.jpg`.
- H exportação: GLB 3.122.020 bytes exportado e reimportado (4 meshes, 1 armature), cena v72 reaberta com `BLUEPRINT_FIT_V72_JSON` presente.

## Vistoria visual (multivista aberta)
- Aba triangular grande da raiz da manga direita **removida**; resta abertura menor no topo do ombro direito com pele aparecendo e pequena dobra/espinho escuro (close-ombros-depois, folha antes/depois).
- Poses G laterais: sem vazamento grande de pele em cotovelo/joelho/agachamento; marcha f30 mostra a abertura do ombro direito; tênis/solas deslocados pré-existentes seguem (fora de escopo).

## Autocrítica / defeitos restantes (por que HOLD)
1. Overlaps do suéter persistem ~850–1150 nas poses principais: faces da transição ainda grandes p/ a convexidade do ombro contra a pele avaliada densa; vértices dentro quase zerados não bastam.
2. Abertura residual topo do ombro direito + 24 normais opostas no suéter.
3. Braço abaixado junto ao corpo (pose v71) sem ganho: manga/torso comprimidos contra a coxa exigem cloth real ou corretivo dedicado.
4. Corretivos geram vértices isolados profundos (mín -51mm cotovelo) por inversa LBS em pesos mistos.
5. Próxima etapa sugerida: densificar a transição com anéis seguindo a superfície offset do deltóide (não só eixo/raio), ou cloth bakeado sobre a action real com a cava já reconstruída; depois re-medir G. Personagem segue qualidade baixa; fit não promove o boneco.

## Arquivos
- PC: `MWBS-VIDEO-STUDIO/01_PROJETOS/TREINAMENTO_3D_RODADA_01/homem-human-v72-blueprint-fit.blend` e `blueprint-fit-v72/` (renders, JSONs, GLB). v70/v71 intactas.
- Local: `diagnostico/` (antes/depois, diagnóstico, wireframe, close ombros, folhas, build JSON), `paineis/` (B–L, testes G, `validacao-fit-v72.json`), `folha-testes-G.jpg`, `folha-paineis-B-L-fit.jpg`, `PLANO-FIT-V72.md`, `visao-preflight.txt`, `scripts/` (build/validação/probes 3–13/candidatos).
- Custo zero via MCP/Bridge, Mixar headless Cycles CPU; sem ComfyUI/Blender/FreeCAD; nada apagado; nada enviado à Zora.
