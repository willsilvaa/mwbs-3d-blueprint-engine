# Gate B — Skin-film projection: HOLD
Criterios predeclarados: {"nota": "candidatos de teste, nao valores finais aprovados; scaling/shrinkwrap generico rejeitado", "offsets_mm": [0.0, 0.5, 1.0, 2.0, 3.0], "pass": "em todas poses: p1>=0mm, negativos<=1% amostras, mediana<=3.5mm, sem regiao mediana<0", "poses": ["neutro_T", "repouso", "braco_abaixado", "braco_elevado", "cotovelo_flexionado"]}
Metodo: skinning analitico amostrado ({'amostras': 3005, 'passo': 92}) mesmo rig m_la01_skeleton, offset ao longo das normais de vertice do guia descartavel (guia protegido intocado, hash conferido), BVH corpo avaliado, signed/unsigned separados, UNKNOWN perto de borda <5mm excluido do signed.
Topologia guia: {"arestas_adjacentes_normais_opostas": 14, "arestas_adjacentes_total": 543260, "boundary_edges": 6216, "faces": 273184, "nonmanifold_edges": 0, "vertices": 276437}
| offset mm | pior p1 (5 poses) | pior min | max negativos | pass |
|---:|---:|---:|---:|---|
| 0.0 | -1.744 | -5.091 | 2056 | False |
| 0.5 | -1.296 | -4.656 | 490 | False |
| 1.0 | -0.922 | -4.222 | 341 | False |
| 2.0 | -1.564 | -3.352 | 261 | False |
| 3.0 | -2.193 | -2.925 | 310 | False |
Leitura honesta: offset uniforme NAO resolve — p1 melhora ate 1,0mm (-0,922) e piora em 2/3mm (normais em regiao concava da axila dobram/cruzam); min amostrado segue negativo mesmo a 3mm (-2,925). Nenhum candidato selecionado; uso do guia para projecao Smart Cut/geracao continua PROIBIDO/HOLD.
Evidencia: malha completa do guia frontal/lateral/costas + overlay corpo + corpo-so (images-base64, render processo separado), heatmaps 720x960 com legenda no manifesto de imagens, scatter overlay. NOT RUN: Cycles OOM/textura packed (medido 0008); evidência 0009 Cycles setup 0008 + clareamento pos-processo declarado nas imagens publicadas (Workbench headless crashou Vulkan; exposure/sun alterados crasharam C++ no render, medido) + heatmap
Bloqueador exato: clearance nao-estavel por offset normal uniforme; menor proxima acao: adaptador adaptativo por regiao/clearance com deteccao de dobra, ou reconstruir guia com folga de projeto — decisao do auditor/dono, nao executada aqui.
