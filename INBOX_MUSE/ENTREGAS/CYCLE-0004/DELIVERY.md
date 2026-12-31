# DELIVERY — CYCLE-0004
- Ordem: `OUTBOX_CHATGPT/ORDENS/CYCLE-0004/CORRECTION-ORDER.md` commit `5808e80` (resumo obrigatório do pai; correção real, só cópia descartável, cena viva exata, sem promoção).
- Data/autor: 2026-12-31 -03, Muse (Optimus). Pre-flight `visao.py` em `logs/visao-preflight.txt` (Bridge conectado, Mixar 90 ferramentas, Brain ativo; garment_forge/MBLab inventariados). MCP sem clique, custo zero, sem ComfyUI/Blender/FreeCAD, nada apagado, Zora não usada, sem segredos.
- Status: **READY_FOR_AUDIT (entrega, cena exata viva aberta + evidência completa); fitting HOLD separado** — interseções restantes, fitting NÃO aprovado/promovido.
- Arquivo: original `homem-human-v72-blueprint-fit.blend` sha256 `ed56f1f08cab2ae5b65d6dc12b95840e6a362cbdcedeb8abeb484fb98cf0548a` idêntico antes/depois/depois-da-aba. Cópia descartável `homem-human-v72-blueprint-fit_CYCLE0004_TESTCOPY.blend`: run1 `e8f62aa65169cd032b51e41222375dbb86f1f270c5b052460ab659d8121f935e`, run2 (final) `a12722ac11495fc444e45cf72fda98405a1d0d5fb836906c33a212defeb98d75`. Cena do arquivo `CAND_human-la`, METRIC 1.0.
- Cena viva: aba separada `CYCLE0004_TESTCOPY_v72`, session `5b4f6af1-8be5-4048-8da6-44ba822fc1d1`, shown+bound, 149 objetos (147 append exatos da cópia). `open_mainfile` é bloqueado pelo sandbox do `execute_bpy_script` (erro registrado em `logs/live-scene-verification.json`), então a aba contém os objetos exatos da cópia via `libraries.load`, não o documento aberto. Nomes ganharam sufixo (`.002/.003`) por homônimos no desktop; identidade provada por mesh_hash idêntico ao JSON run2: corpo `ce9e1991…a0695`, suéter `b315f18d…b727`, calça `113d15a2…6c6`. Overview/hierarquia/details/screenshot `render_viewport` (ref `55af2466ced21300`, 1024×768) em `logs/live-*.json`. Não salvei na aba; hash da cópia conferido depois.

## Solidify reconciliado (objeto exato medido)
Suéter e calça medidos na cópia: **3,5 mm, offset 0,0** (interno −1,75 / externo +1,75 mm), lidos do modifier `espessura_tecido` do objeto exato; JSON confere por assert (teste falha com 4,0). Não há objetos `.002` no arquivo v72/cópia; os `.002` vivos a 4,0 mm de outra aba não são os medidos — se 4,0 fosse referência, folga interna cairia 0,25 mm. Na aba viva os append ganharam sufixo mas bpy exato = 3,5 mm (`get_object_details` arredonda p/ 0.004).

## Correções reais aplicadas (só na cópia)
1. **Causa raiz do espinho de ombro**: shape keys `corr_joelho` (28,435 mm) e `corr_agachamento` (29,477 mm) do **suéter** carregavam deslocamento de ombro direito e somavam em agachamento/joelho. Zeradas (=Basis). Calça `corr_braco_elevado/cotovelo` já zero, conferido.
2. Shape keys de ombro do suéter suavizadas (máx 33,724→23,971 mm elevado; 28,434→23,600 cotovelo), **sem espelhar** (espelhar testado: min elevado −4,547→−14,066 mm, rejeitado).
3. **Topologia local, sem triangular tudo**: 47 pentágonos do suéter → quad+tri via `face_split` (diagonal mais curta), 1 par de tris prioritários unido (`join_triangles`). Suéter 1220q/61t/47n → **1268q/106t/0n**; calça 1318q/2t/0n inalterada. Por região no JSON (antes/depois): tris depois braço superior 63, ombro 15, peito 14, costas 11, cotovelo 3; ngons 0 em todas. Loops intencionais suéter 136 (gola48+punhos20+20+barra48), calça 144 (cós48+barras48+48), unknown 0, missing []. Non-manifold (3+ faces) 0/0; boundary 136/144.
4. **Normais corpo/peças**: winding inconsistente = **0** em corpo/suéter/calça (antes/depois) — normais já consistentes; pares adjacentes dot<0 (corpo 463, suéter 30, calça 6) são dobras agudas, não inconsistência. Flip cego testado em rascunho piorou o sinal e foi revertido; corpo hash inalterado na cópia. Sanidade: corpo 17.996v/17.074f, boundary 1.554, sinal confiança REDUZIDA (corpo aberto) — amostras controladas inalteradas: +20mm 354 concorda/54 discorda/54 unknown; +3mm 326/36/100; −20mm 297/107/58. Sinal continua **não robusto p/ aprovar fitting**; UNKNOWN mantido.
5. **Testado e rejeitado por medição** (melhor ponto medido, sem inflar): push Basis (stretch gancho 2,76→8,86×), push corretivo por pose (BVH cotovelo base 239→269; stretch agachamento calça 2,76→7,67×), suavizar pesos cava (stretch 4,54→3,66× mas min elevado −4,5→−14,7 mm), blend pelvis gancho 40/55/65% (visual melhor a 65%, mas min/BVH/stretch piores). Evidência em `correcoes.push_folga` + log. Causas restantes exigem rebuild de cava/gancho/pesos, fora de offset seguro.

## Scanner v3
Assignment de loops **ótimo** (DP exato, dummy UNKNOWN; doc greedy corrigida), **bbox no custo** (distância bbox-normalizada + diagonal + aspecto), contato vs penetração, unsigned/signed/UNKNOWN separados. Testes adversariais: greedy-fails, ótimo exaustivo, escala 0,5×/2×, translação, rotação, duplicados→UNKNOWN, missing, ambíguo→UNKNOWN, bbox no custo. Limite: DP exponencial em landmarks (3–4 aqui).

## Poses antes→depois (folga interna conhecida mm; BVH base/solidificado; stretch máx)
| pose | peça | min | p5 | mediana | p95 | max | neg | unk | BVH | stretch |
|---|---|---|---|---|---|---|---|---|---|---|
| repouso | suéter | −0,269→−0,269 | 9,079→9,079 | 11,960→11,960 | 22,648→22,648 | 39,230→39,230 | 1→1 | 0→0 | 81/167→81/169 | 1,198→1,198 |
| repouso | calça | 7,526→7,526 | 13,608 | 18,244 | 24,948 | 34,988 | 0 | 0 | 0/0 | 1,0 |
| elevado | suéter | −4,547→−6,349 | 8,584→8,356 | 12,785→12,816 | 24,904→24,784 | 69,787→65,064 | 2→3 | 0 | 65/130→68/142 | 4,537→4,537 |
| elevado | calça | 7,526 | 13,608 | 18,244 | 24,948 | 34,988 | 0 | 0 | 0/0 | 1,0 |
| cotovelo | suéter | −19,190→−19,184 | 7,597→7,383 | 13,174→13,227 | 23,184→22,991 | 36,329→37,045 | 24→24 | 0→1 | 239/501→248/525 | 2,664→2,769 |
| cotovelo | calça | 7,526 | 13,608 | 18,244 | 24,948 | 34,988 | 0 | 0 | 0/0 | 1,0 |
| abaixado | suéter | −30,112→−30,112 | −7,179 | 11,399 | 21,278 | 32,085 | 126 | 0 | 479/962→482/969 | 2,296 |
| abaixado | calça | −15,059 | 9,248 | 18,180 | 24,948 | 34,988 | 36 | 0 | 290/543 | 1,0 |
| joelho | suéter | −3,267→−0,269 | 9,101→9,079 | 13,076→11,960 | 23,905→22,858 | 45,097→39,230 | 3→1 | 0 | 70/148→81/169 | 3,442→1,198 |
| joelho | calça | −1,620 | 9,955 | 17,975 | 24,946 | 34,988 | 3 | 0 | 20/100 | 10,992 |
| agachamento | suéter | −8,638→−8,638 | 8,847→8,842 | 13,069→11,935 | 24,903→23,196 | 63,746→38,236 | 12→9 | 0 | 92/204→99/208 | 4,713→1,198 |
| agachamento | calça | −5,565 | 6,013 | 17,748 | 25,174 | 34,988 | 21 | 0 | 59/269 | 2,762 |
BVH por região×parte do corpo e unsigned por região no JSON. BVH sobe levemente no suéter porque pentágonos viraram 2 faces (mais pares), não por geometria pior.
- **Braço abaixado contato vs penetração** (regra: contato só parte diferente e ≥−3 mm): suéter CONTATO 22 / PENETRAÇÃO 104 / sem 1261 (raw por região×parte no JSON; ex. peito|braco_R −30,112 mm n=3 = penetração profunda, não contato); calça CONTATO 8 / PENETRAÇÃO 28 / sem 1354 (quadril|braco_L −15,059 n=6). Pose abaixada penetra de verdade; não relabelado.
- Ganhos provados: espinho ombro em joelho/agachamento eliminado (stretch 3,44/4,71→1,198×, max 45,1/63,7→39,2/38,2 mm, negativos suéter joelho 3→1, agachamento 12→9), ngons 47→0.
- Defeitos restantes declarados (visual + número): cava/ombro elevado stretch 4,537× e min −6,349; cotovelo interno −19,184 mm/24 neg; gancho agachamento espinhos visíveis e calça −5,565/21 neg, joelho calça stretch 10,992× (gancho); abaixado penetração profunda. **Fitting HOLD.**

## Evidência / testes
`source/` (audit/scanner/fitting + `source/diff/` vs CYCLE-0003), `tests/test_cycle0004.py` **23/23 + REPRODUCIBLE_OK** (run1×run2 métricas idênticas; só run_id/renders/hash salvo e ordem de faces bmesh no mesh_hash do suéter diferem, declarado), `metrics/` 2 JSON, `logs/` (pre-flight, audit run1/run2, testes, live overview/hierarchy/details/verificação), `images-base64/` **14 JPEG** (antes/depois closes ombro/cotovelo/gancho/joelho + 6 poses depois) + manifesto sha256. Reprodução em `tests/REPRODUCAO.md`. Não publicado no GitHub (pai publica).
