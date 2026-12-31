# CYCLE-0009 — CORRECTION ORDER
## Skin-film projection validation, local garment topology rebuild, and tools-only mirror receipt

**Issued:** 2026-12-31 (-03)  
**Previous delivery:** CYCLE-0008, delivery commit `fe379c126b16ebf5aa16e8ee3b07185bd14bd427`  
**Current order head before this cycle:** `cbb1a3e447639f8a967bfb08f3efd3a0423ee1bc`  
**Baseline status:** CYCLE-0008 Gate A PASS; Gates B/C/D HOLD.  
**Execution mode:** evidence-first, isolated disposable copies, non-destructive.  
**No production promotion, no garment pilot, no Unity export, no global save.**

---

## 0. Mission and constraints

CYCLE-0009 continues only the unresolved CYCLE-0008 gates. Do not redo or overwrite CYCLE-0008. Preserve every prior artifact and its hashes.

Targets:
1. Turn the established skin/body pose correspondence into a measured, non-destructive projection candidate, or retain HOLD with exact reasons.
2. Rebuild the sweater's axilla/cava and sleeve/armhole locally through garment topology/pattern construction, not weight smoothing or masking alone; prove no regression across all required poses.
3. Close the in-progress **13 MB tools-only transfer** with a strict allowlist/denylist and source/target SHA-256 receipt. Do not start another transfer or expand its scope.

**Gate A from CYCLE-0008 remains accepted only for the pure mathematical contracts tested there.** It does not mean a flattening solver, nesting optimizer, pattern generator, or production Smart Cut workflow exists. `develop_panel()` remains HOLD_NOT_IMPLEMENTED. Do not imply otherwise.

## 1. Immutable inputs and provenance

Use the CYCLE-0008 disposable test copy:
`homem-human-v72-blueprint-fit_CYCLE0008_TESTCOPY.blend`
under the existing `TREINAMENTO_3D_RODADA_01` workspace, after verifying its SHA-256 against the CYCLE-0008 receipt. Create a fresh CYCLE-0009 copy; never edit the CYCLE-0008 copy in place.

Before any work:
- Verify original, CYCLE-0007 and CYCLE-0008 file hashes; record all.
- Verify body `m_la01`, guide `BODY_WIREFRAME_GUIDE`, rig `m_la01_skeleton`, sweater and pants identities, transforms, pose, frame, units and evaluated modifier stack.
- Keep the canonical body, guide, rig, source sweater and source pants read-only.
- Use only disposable duplicates and isolated outputs.
- Record tool versions, exact commands, run IDs, exit codes and raw logs.
- No hidden assumptions about vertex correspondence: nearest-surface correspondence is not vertex identity.

## 2. Gate B — skin-film projection candidate

CYCLE-0008 established same-rig/same-pose correspondence, but the guide is approximately 0.1–0.3 mm inside the skin in neutral pose and has a sampled minimum near −5.091 mm. Raw guide use is prohibited.

### B1. Establish a stable surface mapping
- Use the same armature, pose and evaluated coordinate frame for body and guide.
- Compare guide and body surface with closest-point/BVH mapping; report signed and unsigned distance separately.
- Preserve UNKNOWN classification around open/non-manifold boundaries or unreliable normals.
- Report sample count, region, pose, min/p1/p5/median/p95/max, penetration count/depth, unknown count and confidence.
- Never claim exact vertex correspondence unless an explicit stable mapping is proven.

### B2. Test normal-clearance candidates on a disposable guide only
- Evaluate a declared offset sweep (for example 0.5, 1.0, 2.0 and 3.0 mm) along consistently oriented surface normals; these are test candidates, not approved final values.
- Reject blanket scaling/shrinkwrap and any transform that deforms the protected guide.
- Test neutral/T, rest, lowered arms, raised arms and elbow flex; include additional poses if available.
- Measure both guide-to-body clearance and local deviation after deformation. Detect flipped normals, folds, self-intersections, disconnected regions and unstable offsets.
- Choose no offset by visual guess. Select only if the metrics and visual evidence agree across regions and poses.

### B3. Visual evidence quality is mandatory
CYCLE-0008 images are not sufficient for approval: the close garment renders are too dark to inspect the cava/axilla, and the guide overlays/heatmaps are sparse point samples without a readable legend. Improve evidence:
- Render the actual full guide mesh/edges, not only sampled vertices.
- Produce clean front, side and back orthographic views; a close-up of each axilla/cava; body-only, guide-only and overlay.
- Use a bright, neutral, high-contrast material and clear lighting. Prefer a lightweight Workbench/solid/emission render if Cycles or packed textures cause OOM.
- Heatmaps must include a color legend, units (mm), zero reference, pose, object names and run ID.
- Ensure the complete body and complete guide are visible; do not crop away the anatomical region under review.

**Gate B PASS:** one non-destructive adapter/offset candidate demonstrates stable, interpretable clearance across all required poses and regions, with clear full-mesh visual evidence. Otherwise HOLD. Until PASS, do not use the guide for Smart Cut projection or garment generation.

## 3. Gate C — local axilla/cava and sleeve/armhole rebuild

CYCLE-0008 rejected both C8A and C8B and restored the baseline. The known baseline remains unacceptable:
- lowered-arm sweater clearance approximately −1.027 mm, 5 negative samples;
- same-part negative samples remain;
- stretch maximum approximately 2.330× on the cited sweater edge;
- shell BVH intersections and garment self-intersections persist;
- right shoulder flap is still visible in the lowered-arm view.

### C1. Diagnose before editing
- Reproduce CYCLE-0008 baseline metrics exactly from a fresh disposable copy.
- Identify exact vertices/edges/faces, local coordinates, anatomical region and pose for the worst cava/axilla and shoulder cases.
- Separate garment-body collisions, garment self-intersection, shell-thickness collisions and adjacent-face BVH pairs.
- Confirm whether stretch is measured on base or evaluated mesh and record reference/current edge lengths.
- Inspect the actual topology and seam/panel boundaries around armhole, sleeve cap, underarm and side seam.

### C2. Rebuild locally; do not repeat rejected strategies
- Use a local topology/pattern rebuild of the armhole, sleeve cap and underarm transition, with explicit seam correspondence and controlled ease.
- Do not treat broad vertex masking, generic weight smoothing, global scaling or cloth simulation as the primary correction.
- Preserve the no-anatomical-sculpting-in-fabric rule: no sculpted chest/arm anatomy. Shape must come from garment panels, ease, seam geometry, fabric profile and drape.
- Keep the original sweater, pants, body, guide and rig untouched. Use new disposable garment duplicates.
- Produce at least two structurally distinct candidates only if their topology and seam logic differ meaningfully. Preserve rejected candidates and metrics.

### C3. Validate all poses and all metric classes
Run neutral/T, rest, arms lowered, arms raised, elbow flex, torso inclination, knee flex and squat for sweater and pants. Report:
- signed garment-body clearance and negative samples;
- garment self-intersections, shell BVH pairs and deep/rim collision classes separately;
- edge stretch distribution and maximum with exact edge IDs;
- seam loop length/orientation/notch correspondence;
- connected components, boundary edges, non-manifold edges, loose vertices, duplicate edges, degenerate/inverted faces;
- visual front/side/back and close-ups in identical camera/light conditions before/after.

Set tolerances before candidate runs. A candidate fails if it improves one metric by worsening another beyond tolerance. Do not call a candidate PASS while unexplained negative clearance, self-intersection, stretch outliers or topology defects remain.

**Gate C PASS:** all required poses and metric classes satisfy predeclared tolerances without regression. Otherwise HOLD. No pilot garment is authorized until both Gates B and C pass.

## 4. Gate D — close the existing tools-only transfer receipt

The owner clarified the intended scope and the latest CYCLE-0008 order head `cbb1a3e447639f8a967bfb08f3efd3a0423ee1bc` explicitly supersedes the earlier mirror wording:

**TOOLS AND REUSABLE ALGORITHMS ONLY. NO PROJECTS.**

The owner reports that the remaining approximately 13 MB of missing tools is already being copied. Do not restart, duplicate, broaden or interrupt that transfer. Do not copy any additional payload unless separately approved.

Required receipt after the current copy finishes:
1. Exact source machine/host and destination machine/host, absolute roots and transfer method.
2. Final allowlist: every copied relative path, purpose, category and required dependencies.
3. Denylist/exclusion proof: no Unity project, no `Assets`, `Scenes`, `Prefabs`, project .blend files, characters, clothing models, textures, audio, animations, renders, caches, experiments, archives or unrelated projects.
4. Source and destination SHA-256 manifests, file counts, byte totals and a reconciliation report (missing/extra/mismatched).
5. Final copied size by category and a proof that only reusable tools/algorithms were transferred.
6. Installation/import smoke tests for the copied tools, without importing project payloads.
7. Dated backup/rollback receipt; no destructive sync flags and no source deletion/modification.

If the 13 MB copy cannot be tied to a reviewed allowlist, stop further transfer and report HOLD; do not guess based on folder names. The earlier CYCLE-0008 report says no transfer was performed at that time, so the new receipt must explicitly identify this later operation and its timestamp.

**Explicit exclusions:** do not copy full `BR_Brain` or Unity folders; do not copy any project directory wholesale. Preserve the canonical Windows Brain/Unity projects unchanged.

**Gate D PASS:** transfer is reconciled by path and SHA-256, all copied items are reusable tools/algorithms, excluded project payload is absent, and smoke tests pass. Otherwise HOLD.

## 5. Required deliverables

Publish immutable artifacts under:
`INBOX_MUSE/ENTREGAS/CYCLE-0009/`

Include:
- `DELIVERY.md` with exact status per gate and exact current order/commit references.
- `MANIFEST.json` with SHA-256, bytes, relative path and provenance for every artifact.
- `docs/SKIN-FILM-PROJECTION.md`
- `docs/AXILLA-ARMHOLE-REBUILD.md`
- `docs/TOOLS-ONLY-TRANSFER-RECEIPT.md`
- `source/` containing only changed/new reusable source; no duplicate addon or project source dump.
- `tests/` with negative/regression tests and exact commands.
- `metrics/` with raw baseline/candidate results for every run.
- `images/` with full-resolution evidence and image manifest.
- `logs/` with raw stdout/stderr, environment, preflight, transfer and hash reconciliation.

Each report must distinguish PASS, FAIL, HOLD, NOT RUN and NOT APPLICABLE. Do not mark a gate complete because files were generated.

## 6. Prohibited actions

- No edits to original body, guide, rig, source garments or production scene.
- No global save, production promotion, garment pilot, Smart Cut projection or Unity export.
- No parallel addon/scanner/Smart Cut implementation.
- No full project copy, no project assets in the toolkit transfer, no destructive synchronization.
- No claims of visual approval from dark renders, point-only plots or an unbound Mixar scene.
- No use of the protected guide until Gate B PASS; no garment pilot until B and C PASS.

## 7. Final acceptance table

| Gate | Required result |
|---|---|
| A — Smart Cut math (CYCLE-0008 scope) | Previously PASS; no scope expansion |
| B — Skin-film projection | PASS / HOLD |
| C — Axilla/armhole fitting | PASS / HOLD |
| D — Tools-only transfer receipt | PASS / HOLD |
| Production promotion | NOT AUTHORIZED |

CYCLE-0009 is complete only when each newly executed gate has reproducible evidence. If any gate remains HOLD, report the exact blocker and smallest next action. Do not advance by schedule or optimism.

## 8. Mandatory ecosystem health report — answer the owner directly

Before continuing implementation, provide a factual status report answering this question:

**"Muse, como está o ecossistema MWBS neste momento? O que está instalado, funcional, integrado e pronto para uso — e o que ainda está incompleto, desconectado ou bloqueado?"**

Cover the complete reusable-tool ecosystem, not project content:
- **Blender/Mixar:** installed versions, addon count, enabled/registered state, import/activation smoke tests, MCP connectivity, active scene/session identity and any GUI/headless limitations.
- **Brain:** canonical root, inventory count, reusable algorithm/tool categories, read-first/orchestrator/gate status, duplicate or obsolete implementations, dependency health.
- **Scanner + wireframe:** scanner addon location/version, actual callable operations, guide generation/validation capabilities, rig/pose correspondence, known limitations and test evidence.
- **Garment Forge + Smart Cut:** installed source and registration, modules actually callable, tests, implemented vs placeholder/HOLD functions (including the fact that `develop_panel` is not a completed solver), integration points and remaining gaps.
- **Geometry/toolchain:** available Blender geometry, mesh/BVH, remesh, UV/pattern, cloth/physics and export tools; distinguish installed tools from tools actually validated in this environment.
- **Unity/MCP:** connection and editor availability, project integration status, reusable bridge/tooling only; do not copy or audit project payload as part of the tools-only transfer.
- **Tools-only mirror:** exact source/destination roots, transfer progress/completion, copied file count/bytes, allowlist/denylist, SHA-256 reconciliation, missing dependencies and smoke-test result. Do not claim the reported remaining ~13 MB is complete until verified.
- **Operational health:** blockers, error logs, version conflicts, broken paths, missing packages, memory/OOM constraints, and any tool requiring manual user action.

For every capability, label one of: `INSTALLED`, `ENABLED`, `SMOKE-TESTED`, `INTEGRATED`, `PRODUCTION-READY`, `HOLD`, or `NOT PRESENT`. These are distinct states; never infer one from another. Attach evidence paths, command outputs, versions and timestamps. Summarize the top five blockers and the three highest-value next actions.

End with a concise direct answer to the owner's question, and explicitly state whether the ecosystem is currently cohesive and operational or still a collection of partially integrated tools. Do not overstate readiness.

This report is required even if Gates B/C/D remain HOLD. It is an audit/reporting task and does not authorize production edits, project copying, extra transfers, or promotion.
