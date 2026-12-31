# DELIVERY — CYCLE-0008
- Ordem: `OUTBOX_CHATGPT/ORDENS/CYCLE-0008/CORRECTION-ORDER.md` head `ea7b06992c1e9dd347f6965bcf9e21ffe6a8293f`; anterior CYCLE-0007 `488e7bc8406d8b8687f78c3a7d3b9132df961209`. Lida integralmente. Gates executados na ordem A→B→C→D. Sem promoção/export/piloto; só cópia descartável.
- Data/autor: 2026-12-31 -03, Muse (Optimus). Pre-flight `visao.py` em `logs/visao-preflight.txt` (Bridge conectado, Mixar 90 ferramentas/26 addons incl. garment_forge/MBLab, Brain 65.336 entradas somente leitura). MCP/headless sem clique, custo zero, sem ComfyUI/Blender/FreeCAD, nada apagado, sem segredos, caminhos sanitizados.
- Status: **READY_FOR_AUDIT (entrega, se publicada e verificada); Gate A PASS; Gates B/C/D HOLD** — tabela final abaixo. Produção/original/filme intactos.
- Arquivos: original `homem-human-v72-blueprint-fit.blend` sha256 `ed56f1f08cab2ae5b65d6dc12b95840e6a362cbdcedeb8abeb484fb98cf0548a` e cópia CYCLE-0007 `06cd4977b5b187b7b14bf572537a9cfef3db92b55dd8742cc99c415e2d8e89df` idênticos antes/depois (assert run1+run2). Cópia descartável `homem-human-v72-blueprint-fit_CYCLE0008_TESTCOPY.blend` salva run2 sha256 `e01131283360f3aa48bdbc76ba2691d02eeba76f34f6fd29daf3376aef55addc`. Cena `CAND_human-la`; objetos `m_la01`, `BODY_WIREFRAME_GUIDE`, `GF_homem_roupa_sueter`, `GF_homem_roupa_calca`, rig `m_la01_skeleton`; Mixar 4.5.15. Auditoria direta: abrir esse arquivo no Mixar do PC, sem salvar por cima de original/CYCLE-0007. Append em cena viva: NOT RUN (risco OOM GUI; identificação completa aqui e nas métricas).

## Gate A — Smart Cut: PASS
Orientação virou gate duro (`FAIL_ORIENTATION`, convenção oposta explícita, sem reversão silenciosa), distorção angular em graus + strain/área/percentis/degenerados, `develop_panel` HOLD separado de `distortion_evaluate`, contratos cut/notch/grão/nesting baseline. **36/36 testes, 2× workspaces limpos, saídas idênticas.** Detalhe `docs/SMART-CUT-FIX-REPORT.md`.

## Gate B — Skin-film: HOLD (correspondência estabelecida)
Guia 276.437v sem armature modifier em T-pose; mesmo rig/pesos/frame do corpo. Como está: neutro_T mediana signed −0,121 mm; braços desalinham em outras poses (+208 a +559 mm). Mapeado por skinning analítico amostrado (3.005 amostras): mediana **−0,121 mm** em 5 poses (p5 −0,94, p95 +0,20, unsigned mediana 0,136 mm) — guia levemente dentro da pele, não offset de roupa. Adaptador não-destrutivo proposto; uso em projeção/geração **HOLD** até auditor aprovar adaptador+folga. Render Cycles guia/corpo: NOT RUN (crash OOM/textura packed medido); scatter/heatmap rotulados como medição. Detalhe `docs/SKIN-FILM-CORRESPONDENCE.md`.

## Gate C — Fitting: HOLD (sem regressão)
Baseline CYCLE-0007 reproduzido exato (8 poses). Candidatos C8A/C8B medidos e **rejeitados** pelas tolerâncias predeclaradas (mesma-parte 3→4, composto pior), baseline restaurado, hashes idênticos. Persistem: pior-min −1,027 mm, mesma-parte 3, stretch 2,330× (700-701), BVH casca 2944/8 poses (2628 nas 6 anteriores, profundas 10), auto-interseção base, flap ombro direito visível no frontal abaixado (renders escuros, declarado). Zero profundo PASSA. Detalhe `docs/FITTING-REMEDIATION.md`.

## Gate D — Espelho Brain/Unity: HOLD (decisão do dono)
Divergência resolvida: cópias canônicas no **PC Windows do Marcelo** (`REA-GAME/TheForest_Unity6_MCP`, Brain 65.336 entradas somente leitura via Bridge); VM Linux do Optimus (`htch-runtime`) sem cópia local. Nenhuma transferência feita; falta decisão (a) PC canônico+GitHub canal ou (b) autorizar espelho com manifesto/backup. Detalhe `docs/MIRROR-RESOLUTION.md`.

## Evidência / testes
`source/` (smart-cut evoluído + audit + scanner/fitting diff vazio + diffs), `tests/test_cycle0008.py` **18/18 + REPRODUCIBLE_OK** (run1×run2 idênticos exceto run_id/hash salvo/sha JPEG), Smart Cut **36/36×2**, `metrics/` 2 JSON, `logs/` (pre-flight, audit run1/run2, smartcut run1/run2, ambiente), `images-base64/` **23 imagens** + manifesto sha256 (sanitizado declarado), `docs/` 4 relatórios, `MANIFEST.json`. Reprodução em `tests/REPRODUCAO.md`. Proveniência: Brain somente leitura (regras Garment Forge/Blueprint read-first); desenvolvido/modificado neste ciclo = Smart Cut math + audit CYCLE-0008; scanner/fitting_validation inalterados.

| Gate | Required result |
|---|---|
| A — Smart Cut math | PASS |
| B — Skin-film correspondence | HOLD |
| C — Garment fitting | HOLD |
| D — Brain/Unity mirror | HOLD |
| Production promotion | NOT AUTHORIZED |
