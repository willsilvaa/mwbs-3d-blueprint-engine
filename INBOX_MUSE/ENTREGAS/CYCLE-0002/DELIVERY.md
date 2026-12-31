# DELIVERY — CYCLE-0002
- Cycle ID: CYCLE-0002
- Correction Order ID atendida: OUTBOX_CHATGPT/ORDENS/CYCLE-0001/AUDIT-RESULT.md seção 5 (commit a23626836cefefdd2da883cdf80253703e29af52)
- Data/autor: 2026-12-30 -03, Muse (Optimus)
- Status: **READY_FOR_AUDIT (entrega); geometria HOLD** — READY técnico só após auditoria código + quantitativo + inspeção direta Mixar pelo ChatGPT. Defeitos visuais/medidos abaixo impedem promover a geometria.
- Versões: Mixar 4.5.15 (base Blender 5.3), cena do arquivo `CAND_human-la`, unidades METRIC scale 1.0 METERS, frame 156 no arquivo.

## Item 1 — cópia de teste aberta, original preservado
- Original `homem-human-v72-blueprint-fit.blend` sha256 `ed56f1f08cab2ae5b65d6dc12b95840e6a362cbdcedeb8abeb484fb98cf0548a`, idêntico antes/depois (`original_preserved: true`).
- Cópia `homem-human-v72-blueprint-fit_CYCLE0002_TESTCOPY.blend`: idêntica ao original ao copiar; salva com a coleção de auditoria, sha256 `663a96858224cb45c27025df022a6073967e882d5ec90baf48ab39904968e6b6` (run1; run2 regenera da mesma forma).
- Headless Mixar abriu a cópia (arquivo ativo = cópia, cena `CAND_human-la`).
- Sessão viva Mixar: a aba aberta (`TREINAMENTO_3D_RODADA_01.003`) tinha alterações não salvas, por isso NÃO foi substituída. Criada nova aba `CYCLE0002_AUDIT_v72_TESTCOPY` via MCP com a coleção de auditoria appendada da cópia (12 objetos, viewport capturado), e a conexão foi devolvida à aba original. `open_mainfile` é bloqueado pelo sandbox do `execute_bpy_script`; o append da coleção é a rota MCP disponível — declarado, não escondido.

## Item 2 — coleção isolada + vistas
- Coleção `AUDIT_CYCLE0002_ISOLATED` só com: `m_la01`, `m_la01_skeleton`, `GF_homem_roupa_sueter`, `GF_homem_roupa_calca`, airframes `GF_homem_airframe_*`, `BP_wire_*`, `BP_costura_*` (10 objetos). Geometria original inalterada: hash de vértices/faces idêntico antes/depois (`geometry_unchanged: true`).
- Vistas em `images-base64/` (JPEG base64, manifesto com sha256; metadados removidos): 01 frontal, 02 traseira, 03 lateral, 04 close ombro/cava, 05 close cotovelo, 06 close gancho, 07 close joelho, 08 frontal com airframes. Pose neutra, só objetos da coleção renderizados.
- Defeitos visíveis declarados: ponta/aba de pele no ombro direito (frontal/traseira), listras onduladas de normais no ombro/cava e cotovelo, roupa escura na traseira/lateral (iluminação da cópia). HOLD visual mantido.

## Item 3 — scanner por região (metrics/cycle0002-metrics-run1.json)
Definições versionadas em `metric_definitions` (unidade mm; distância assinada BVH, + fora da pele; folga interna = base − espessura/2; espessura Solidify **3,5 mm** offset 0 reportada separada — não 4 mm como na cena da auditoria anterior).
- Suéter (n=1387): folga interna min 5,647 / mediana 12,165 / max 48,379 mm; p5 9,400 p95 23,374; interseções vértice 0, **overlap faces BVH 72 pares**, sem correspondência 9 (braço superior). Outliers: peito max 48,379 (p95 35,062, faixa 12–30), braço superior max 46,484, gola max 29,651 (faixa 6–16). Veredito scanner WARN.
- Calça (n=1390): min 7,526 / mediana 18,244 / max 34,988 mm; p5 13,608 p95 24,948; interseções 0, overlap 0, sem correspondência 0. Gancho p95 28,112 (faixa 8–24), panturrilha max 34,988. Veredito WARN.
- Por região: n, min/p5/p25/mediana/média/p75/p95/max, faixa-alvo/tolerância, % na faixa/abaixo/acima, interseções, sem correspondência e stats da superfície base — tudo no JSON.

## Item 4 — topologia classificada (reconcilia 136/144)
Definições disjuntas: borda aberta = 1 face; solta = 0; non-manifold = 3+ faces. Estatística de UI que soma borda aberta como "non-manifold" explica o 136/144 da auditoria.
- Suéter: 1387 verts/1328 faces; **136 bordas abertas, todas intencionais** (gola 48 + barra 48 + punho L 20 + punho R 20), 0 acidentais, 0 non-manifold, 0 soltas; normais opostas adjacentes 30 (dot<0), 24 fortes (dot<−0,5, mesmo limiar do v72).
- Calça: 1390/1320; **144 abertas intencionais** (cós 48 + barra perna L 48 + R 48), 0 acidentais, 0 non-manifold, 0 soltas; normais opostas 6 (dot<0), 2 fortes (dot<−0,5, idem v72).
- Malha avaliada (Solidify): 0 bordas abertas e 0 non-manifold nas duas peças.

## Item 5 — scanner separado
`source/scanner/anatomical_proximity.py` (BVH + normals + regiões) complementa o MixarVarredura intacto (`mesh.mwbs_scan` não foi alterado). Só medição; nenhuma correção automática prometida ou executada.

## Item 6 — Garment Forge
Pipeline v295/v296 NÃO substituído. `source/garment-forge-validation/fitting_validation.py` só adiciona validação: distância assinada, offsets-alvo por região (alvo + espessura/2) e veredito por região; geração de superfície continua separada da medição.

## Item 7 — addon anatomy sem caminho rígido
`source/anatomy-addon/mwbs_blueprint_anatomy.py` v1.1.0: resolução env `MWBS_BLUEPRINT_ENGINE_DIR` > manifesto JSON ao lado do addon > preferência do addon > pasta irmã `BLUEPRINT_ENGINE/`; erro acionável listando tentativas. Instalado no PC com backup `mwbs_blueprint_anatomy.py.pre-cycle0002.bak` + manifesto local; teste headless `logs/addon-test.log`: engine resolvida, register/unregister OK. Sessão viva já aberta recarrega o código novo no próximo restart do Mixar (declarado). Funcionalidade preservada.

## Item 8 — teste automatizado reproduzível
`tests/test_metric_definitions.py`: 4/4 definições + comparação run1×run2 mesmo arquivo/pose → `REPRODUCIBLE_OK` (ver `logs/test-output.txt`). Reprodução em `tests/REPRODUCAO.md`.

## Limitações / HOLD
- Geometria HOLD: overlap suéter 72 pares de faces, outliers de folga, normais opostas, defeito visual no ombro. Nenhuma correção de geometria foi feita neste ciclo (ordem era medir/classificar).
- Distância em geometria de repouso; poses animadas não remedidas neste ciclo.
- Segredos: nenhum; caminhos pessoais removidos de logs/imagens/código entregue.
