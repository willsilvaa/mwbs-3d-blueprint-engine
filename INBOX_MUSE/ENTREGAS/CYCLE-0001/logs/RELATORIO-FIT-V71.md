# MWBS Blueprint Engine — Correção crítica de fit anatômico (v71)
**Estado: HOLD** — fit em repouso corrigido e medido, mas deformação em poses ainda atravessa a pele e resta uma aba na raiz da manga direita. Não é READY.
## Causa raiz auditada
A roupa (`GF_homem_roupa_sueter`, `GF_homem_roupa_calca`) nasceu sobre o corpo anime `m_an02` por perfis elípticos escalados e foi reutilizada no corpo humano `m_la01` sem reconstrução; os pesos também vieram do corpo anime (suéter com pelvis/thigh/hand/fingers, calça com foot/toes). Resultado: invólucro inflado com ombreiras, pele vazando onde a elipse cruzava o corpo humano. A v70 ficou intacta; a correção foi salva como `homem-human-v71-blueprint-fit.blend` no PC, com originais preservados ocultos (`*_v70_preservado`).
## Método (sistema existente, sem sistema paralelo)
- Pre-flight `visao.py` executado; Bridge/Brain consultados (V294/V298 Garment Forge: BVH, pesos por região, QA de colisão em poses).
- Projeção por região anatômica para a superfície real do corpo (BVH closest point, candidatos anatômicos por região), **sem offset uniforme**.
- Folga interna configurável por região (mín/alvo/máx em mm): gola_pescoco 6/10/16, ombro 10/16/26, peito 12/19/30, costas 12/19/30, abdomen 12/19/30, barra_sueter 12/19/30, braco_superior 10/16/26, cotovelo 9/15/24, antebraco 8/13/22, punho 6/10/16, cintura_cos 11/17/27, quadril 12/19/30, gancho 8/14/24, coxa 12/19/30, joelho 11/17/27, panturrilha 12/19/30, tornozelo_barra 12/19/30.
- **Espessura separada da folga:** Solidify 3,5 mm; alvo da superfície base = folga interna + meia espessura.
- Suavização topológica do campo de deslocamento, anti-espinho, reparo da junção manga/tronco, resolução de colisão (superfície interna nunca dentro da pele em repouso).
- Pesos retransferidos do corpo humano (KDTree 10 vizinhos, grupos permitidos por peça, filtro de lado, twist mapeado para o osso principal, suavização topológica 16 iterações, top-4 normalizado).
- Wireframe/costuras Blueprint regenerados das arestas reais da malha corrigida; dados em `BLUEPRINT_FIT_V71_JSON` na cena.
## Antes/depois medido (distância interna pele–roupa, repouso)
- Suéter: mediana 29.5 → 14.9 mm; média 26.97 → 14.88 mm; mín -74.36 → 2.37 mm; máx 72.97 → 33.8 mm; vértices dentro 97 → 0.
- Calça: mediana 31.04 → 18.1 mm; média 34.94 → 18.05 mm; mín -35.99 → 6.03 mm; máx 105.06 → 27.55 mm; vértices dentro 111 → 0.

| Peça/região | Faixa mm | Mediana depois | % na faixa | Dentro |
|---|---|---|---|---|
| sueter/abdomen | [12, 19, 30] | 19.17 | 100.0 | 0 |
| sueter/antebraco | [8, 13, 22] | 10.69 | 92.9 | 0 |
| sueter/barra_sueter | [12, 19, 30] | 18.46 | 100.0 | 0 |
| sueter/braco_superior | [10, 16, 26] | 14.01 | 82.6 | 0 |
| sueter/costas | [12, 19, 30] | 19.12 | 97.2 | 0 |
| sueter/cotovelo | [9, 15, 24] | 13.0 | 85.0 | 0 |
| sueter/gola_pescoco | [6, 10, 16] | 10.98 | 81.3 | 0 |
| sueter/ombro | [10, 16, 26] | 13.86 | 100.0 | 0 |
| sueter/peito | [12, 19, 30] | 17.97 | 98.7 | 0 |
| sueter/punho | [6, 10, 16] | 9.74 | 100.0 | 0 |
| calca/cintura_cos | [11, 17, 27] | 16.58 | 100.0 | 0 |
| calca/coxa | [12, 19, 30] | 18.19 | 100.0 | 0 |
| calca/gancho | [8, 14, 24] | 13.54 | 94.8 | 0 |
| calca/joelho | [11, 17, 27] | 18.67 | 99.0 | 0 |
| calca/panturrilha | [12, 19, 30] | 18.87 | 100.0 | 0 |
| calca/quadril | [12, 19, 30] | 18.37 | 98.6 | 0 |
| calca/tornozelo_barra | [12, 19, 30] | 20.13 | 100.0 | 0 |

## Topologia
- GF_homem_roupa_sueter: 1096 verts, 1030 faces (1030 quads), 1 componente, 0 desconectados, 0 degeneradas, 0 não-manifold, 7 normais opostas entre vizinhos, 136 arestas de borda (aberturas: gola/barra/punhos e cós/barras).
- GF_homem_roupa_calca: 1390 verts, 1320 faces (1318 quads), 1 componente, 0 desconectados, 0 degeneradas, 0 não-manifold, 5 normais opostas entre vizinhos, 144 arestas de borda (aberturas: gola/barra/punhos e cós/barras).

## Diagnóstico de distância
Verde = dentro da faixa da região; amarelo = fora da faixa; vermelho = interseção; azul = sem correspondência válida. Antes: predominância amarela com vermelho em ombros/gancho/panturrilhas. Depois: predominância verde nas vistas frontal/lateral/traseira/3D, amarelo residual em braços/gola. Folhas em `diagnostico/folha-antes-depois.jpg` e `diagnostico/folha-wire-diag.jpg`.

## Testes A–H
- A frontal / B lateral / C traseiro: imagens antes/depois + painéis D/E/F/L — fit vestindo o corpo, ombreiras removidas; aba residual na manga direita visível.
- D diagnóstico: frontal/lateral/traseira/3D antes/depois gerados.
- E ombros/mangas: ombro 100% na faixa em repouso; raiz da manga direita ainda com aba/dobra (defeito declarado).
- F joelhos/cotovelos: cotovelo mediana 13,0 mm, 85% na faixa; joelho dentro da faixa majoritária (ver tabela).
- G deformação: **reprovado/HOLD** — overlaps roupa×corpo em poses (pares de triângulos): pose neutra/GF_homem_roupa_sueter: 1157 overlaps; pose braco_elevado/GF_homem_roupa_sueter: 5666 overlaps; pose braco_elevado/GF_homem_roupa_calca: 2250 overlaps; pose cotovelo_flexionado/GF_homem_roupa_sueter: 3181 overlaps; pose joelho_flexionado/GF_homem_roupa_sueter: 1157 overlaps; pose joelho_flexionado/GF_homem_roupa_calca: 1616 overlaps; pose agachamento/GF_homem_roupa_sueter: 1195 overlaps; pose agachamento/GF_homem_roupa_calca: 3197 overlaps; pose marcha_f30/GF_homem_roupa_sueter: 1821 overlaps; pose marcha_f30/GF_homem_roupa_calca: 1538 overlaps; pose corrida_f60/GF_homem_roupa_sueter: 1930 overlaps; pose corrida_f60/GF_homem_roupa_calca: 2113 overlaps. Vértices dentro por pose no JSON de validação; marcha f30 e corrida f60 também atravessam.
- H exportação/leitura: GLB exportado e reimportado no Mixar (2.853.032 bytes, 4 meshes, 1 armature), cena v71 reaberta com texto de fit presente.

## Rig
Painel B com os 71 bones reais, juntas e ligações pai-filho do `m_la01_skeleton`; hierarquia completa no JSON. Pesos da roupa agora só de grupos coerentes por peça (sem thigh/hand/fingers no suéter, sem foot/toes na calça).

## Defeitos restantes (por que HOLD)
1. Aba/dobra na raiz da manga direita com pele aparecendo (close em `diagnostico/close-ombros-depois.jpg`); 7 normais opostas no suéter, 5 na calça.
2. Deformação: roupa atravessa a pele em braço elevado, cotovelo/joelho flexionados, agachamento, marcha e corrida — skinning sem colisão/cloth não sustenta o fit fora do repouso.
3. Calça ainda justa tipo skinny em relação à referência; tênis/solas pré-existentes aparecem deslocados nos painéis (fora do escopo desta correção, não mexidos).
4. Próxima etapa necessária: reconstruir a transição cava/manga proceduralmente e adicionar colisão em pose (cloth ou correção por pose) antes de qualquer READY.

## Arquivos
- PC: `MWBS-VIDEO-STUDIO/01_PROJETOS/TREINAMENTO_3D_RODADA_01/homem-human-v71-blueprint-fit.blend` e `blueprint-fit-v71/` (renders, JSONs, GLB).
- Local: `diagnostico/` (antes/depois, diagnóstico, wireframe, JSON), `paineis/` (A–L, testes G, validação), `folha-paineis-A-L-fit.jpg`, `folha-testes-G.jpg`, `scripts/` (build/validação/probes), `PLANO-FIT-V71.md`, `auditoria-v70.json`.
- Custo zero via MCP/Bridge, Mixar headless Cycles CPU; sem ComfyUI/Blender/FreeCAD; nada apagado; nada enviado à Zora.
