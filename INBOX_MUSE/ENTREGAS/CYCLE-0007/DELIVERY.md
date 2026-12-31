# DELIVERY — CYCLE-0007
- Ordem: `OUTBOX_CHATGPT/ORDENS/CYCLE-0007/CORRECTION-ORDER.md` commits `47c6e3a` (ordem) + `c5c595b` (skin-film) + `63c7c3c` (Smart Cut) + `334106e` (espelho Brain/Unity); auditoria CYCLE-0006 `6db1aed` (commit auditado `209ed73`). Lidos integralmente. Sem promoção/export; só cópia descartável.
- Data/autor: 2026-12-31 -03, Muse (Optimus). Pre-flight `visao.py` em `logs/visao-preflight.txt` (Bridge conectado, Mixar 90 ferramentas, Brain 65.336 entradas; garment_forge/MBLab inventariados). MCP/headless sem clique, custo zero, sem ComfyUI/Blender/FreeCAD, nada apagado, sem segredos, caminhos sanitizados (inclusive comentário JPEG dos renders removido por re-encode, declarado no manifesto de imagens).
- Status: **READY_FOR_AUDIT (entrega); fitting HOLD; skin-film/Smart Cut piloto HOLD; espelho HOLD** — ver gates por seção. Produção/original/filme intactos.
- Arquivo: original `homem-human-v72-blueprint-fit.blend` sha256 `ed56f1f08cab2ae5b65d6dc12b95840e6a362cbdcedeb8abeb484fb98cf0548a` idêntico antes/depois (assert no script, run1+run2). Cópia descartável `homem-human-v72-blueprint-fit_CYCLE0007_TESTCOPY.blend` salva sha256 `06cd4977b5b187b7b14bf572537a9cfef3db92b55dd8742cc99c415e2d8e89df` (run1=run2).
- Cena viva: aba `CYCLE0007_TESTCOPY_v72`, session `0d3a8735-a7ec-444a-86bf-00d3ab5a7c84`, 149 objetos (147 append exatos via `libraries.load`; `open_mainfile` bloqueado no sandbox, declarado). Objetos vivos: corpo `m_la01.005` hash `ce9e1991…a0695`, suéter `GF_homem_roupa_sueter.006` hash `cf273b89…56a40`, calça `GF_homem_roupa_calca.006` hash `5f6025fd…cb9d` — idênticos ao JSON run2 depois. Guia vivo `BODY_WIREFRAME_GUIDE.004`. Solidify vivo exato via bpy: `thickness=0.0035000001080334187`, `offset=0.0`, `use_even_offset=False`, `use_quality_normals=True` nas duas peças (`logs/live-verify.json`). Não salvei na aba.

## A/B1 — Filme skin-surface: descoberta somente leitura (HOLD para uso como superfície)
`BODY_WIREFRAME_GUIDE` é mesh real (datablock `MBLab_human_male.001`, coleção `BodyScan_m_la01`): 276.437 vértices / 549.476 edges / 273.184 faces, `hide_select=True`, `hide_render=True`, display WIRE, sem modifiers/shape keys, vertex groups do rig, bbox 1,585×0,316×1,830 m (braços abertos, T-pose), custom properties `status=GUIDE_ONLY_NOT_ANATOMICAL_SCAN`, `source_object=m_la01`, `coordinate_assumption=Z_UP`. Distância assinada amostrada (3.005 vértices) à superfície do corpo atual: mediana **+70,2 mm**, p5 −4,7, p95 +269,5 — ou seja, **o filme NÃO está sobre a pele do corpo na pose atual** (é o corpo subdividido em T-pose, sem armature modifier). Não foi editado/desbloqueado/escalado (hash de vértices `13303f6e…dde` registrado). Conclusão B2/B3: derivar guia de trabalho por offset normal a partir dele exige antes resolver correspondência de pose/rig (aplicar armature/pose ao filme ou regenerar o filme na pose) — **HOLD**, não inventei correspondência. Corpo baseline preservado: 17.996 vértices / 17.074 faces, hash inalterado.

## B6 — Smart Cut: mapa + matemática pura (piloto HOLD por B6.5.6)
`docs/SMART-CUT-INTEGRATION-MAP.md`: 8 módulos existentes inspecionados no Brain (somente leitura) com papel/limite/uso; pipeline B6.2 mapeado estágio a estágio. `source/smart-cut/smart_cut_pattern_math.py` (sem bpy, sem addon novo): resampling de loop, par de costura com rejeição de invertida/desigual + ease, distorção de flattening 3D→2D com gate HOLD não-desenvolvível, offset margem de costura (linha de corte ≠ costura), notches por fração de arco, checagem de grão/bias, marker/nesting com regra de rotação. Testes `tests/test_smart_cut_pattern_math.py` **13/13 PASS** determinísticos. Piloto camiseta vivo **não executado**: B6.5.6 exige autorização após o mapa; faltam também referências/landmarks com confiança e perfil de tecido real (declarados no mapa, nada inventado).

## C — Blockers de fitting do CYCLE-0006 (antes = estado auditado reproduzido)
Baseline reproduzido e travado em teste: suéter abaixado 4 negativos min −0,825 mm stretch 2,346×; calça abaixado stretch 2,016×; casca BVH 2922 (profundas 188, rasas 81). Tentativas guardadas por score (neg + 5·mesma-parte + 10·profundo + stretch>2): **A7** mascarado frac 0,5 cap 6 mm alvo mesma-parte 3,5 mm stretch 1,7 → score 23→**18** (A7_2 sem melhora, revertido); **C7** gentil desde o antes → score 29, rejeitado por composto com penalidade de pior-min. Vencedor A7, com trade-off declarado abaixo.
| pose | peça | min mm antes→depois | neg | BVH base/solid | stretch máx |
|---|---|---|---|---|---|
| repouso | suéter | 2,356→2,356 | 0→0 | 84/178→84/174 | 1,140→1,140 |
| repouso | calça | 7,550→7,550 | 0→0 | 0/0→0/0 | 1,0→1,0 |
| elevado | suéter | 0,510→0,510 | 0→0 | 79/212→79/184 | 1,837→1,789 |
| elevado | calça | 7,550→7,550 | 0→0 | 0/0 | 1,0 |
| cotovelo | suéter | 0,624→**1,451** | 0→0 | 265/613→265/554 | 1,627→1,655 |
| cotovelo | calça | 7,550→7,550 | 0→0 | 0/0 | 1,0 |
| abaixado | suéter | −0,825→**−1,027** | 4→**5** | 358/846→352/764 | 2,346→2,330 |
| abaixado | calça | −0,089→−0,203 | 2→2 | 204/457→202/456 | 2,016→**1,987** |
| joelho | suéter | 3,205→3,205 | 0→0 | 80/171→80/170 | 1,142→1,142 |
| joelho | calça | 0,446→0,462 | 0→0 | 10/44→10/26 | 1,986→1,890 |
| agachamento | suéter | 0,501→0,502 | 0→0 | 80/180→80/168 | 1,145→1,145 |
| agachamento | calça | 0,468→0,459 | 0→0 | 49/221→45/132 | 1,854→1,796 |

1. **Mesma-parte suéter abaixado**: 3→**2** (não zerou); total de negativos 4→5 e pior min −0,825→−1,027 mm — **piora local declarada**, aceita só pelo composto (mesma-parte e stretch da calça melhoram, casca melhora muito); gate não fecha. Próximo salto real continua sendo rebuild local cava/axila (topologia/pesos), não mais solver mascarado — três candidatos medidos (A7/C7 + passes) não zeram sem piorar outra métrica.
2. **Stretch >2×**: 2→**1** aresta — calça 318-319 resolvida (2,016→1,987×); suéter 700-701 persiste 2,346→2,330×.
3. **Casca Solidify**: variantes testadas na casca avaliada (6 poses): crease inner/outer 0,5 e offset_clamp 0,5 **sem efeito** (2895 pares, profundas 159 — iguais ao baseline pós-geometria); **`use_even_offset=False`** (quality_normals já era True no baseline) → BVH solidificado 2922→**2628**, profundas **188→10**, rasas 81→29, base 1209→1197. Mantida por medição; thickness 3,5 mm exato e offset 0 intactos. Ressalva honesta: even-offset desligado muda a uniformidade local da espessura da casca nas dobras — é exatamente o mecanismo que elimina os spikes de miter; auditor decide se aceita como estratégia ou exige alternativa.
4. Solidify exato mantido e exposto (acima). Scanner/fitting diff vazio vs CYCLE-0006; gates não enfraquecidos.
5. Wireframe limpo: closes 960×720 fio 0,7 mm escuro (antes 640×480 fio 1,4 mm claro = moiré), mesma câmera/pose/luz/material antes/depois. Defeito visual persistente declarado: abertura/flap de pele no ombro direito visível no frontal abaixado antes e depois.

## F — Espelho Brain/Unity: inventário (HOLD)
`docs/MIRROR-INVENTORY.md`: **não há cópia local de BR_Brain nem do projeto Unity nesta workstation** (busca registrada); premissa da ordem não se verifica aqui. Nenhuma sincronização feita. Falta decisão do Marcelo (criar espelho completo com manifesto/backup ou declarar PC+GitHub como fontes) — volume/rota com gate próprio.

## Gates depois
- Zero profundo (<−3 mm): **PASSA**. Zero mesma-parte: **não** (2). Zero stretch >2×: **não** (1). Zero BVH solidificado: **não** (2628, profundas só 10). Aberturas intencionais preservadas, ngons 0, non-manifold 0.
- **Fitting HOLD** (não aprovado/promovido/exportado). Método skin-film **HOLD** (correspondência de pose). Smart Cut piloto **HOLD** (autorização B6.5.6). Espelho **HOLD** (decisão).

## Evidência / testes
`source/` (audit + scanner/fitting diff vazio + smart-cut + `source/diff/`), `tests/test_cycle0007.py` **33/33 + REPRODUCIBLE_OK** (run1×run2 idênticos exceto run_id/renders/hash salvo, declarado), `tests/test_smart_cut_pattern_math.py` **13/13**, `metrics/` 2 JSON, `logs/` (pre-flight, audit run1/run2, live scenes/overview/hierarchy/verify), `images-base64/` **24 JPEG** antes/depois + manifesto sha256 (sanitizado declarado), `docs/` (mapa Smart Cut, inventário espelho), `MANIFEST.json` sha256 de todos os arquivos. Reprodução em `tests/REPRODUCAO.md`.
