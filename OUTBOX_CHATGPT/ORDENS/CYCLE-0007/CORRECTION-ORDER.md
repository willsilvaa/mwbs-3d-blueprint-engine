# CYCLE-0007 — CORRECTION ORDER + SKIN-SURFACE TAILORING WORKFLOW
Parent audit: OUTBOX_CHATGPT/ORDENS/CYCLE-0006/AUDIT-RESULT.md
Status: CYCLE-0006 partial improvement accepted; fitting remains HOLD. This order supersedes the previous CYCLE-0007 text and adds the mandatory garment-construction method. No production approval is implied.

## A. Preservation and cycle isolation
1. Work only in the designated disposable/staging copy derived from the verified v72 source. Preserve the original source SHA-256, production meshes, rig, skin and all unrelated scene tabs.
2. Do not edit, scale, unlock, rename, delete, apply modifiers to, or otherwise mutate the original skin or its existing skin-surface wireframe film.
3. The body wireframe is a reference film lying directly over the character's skin. Treat it as a protected anatomical surface guide, not as a garment and not as a body mesh to resize. It may be non-selectable in the viewport; do not attempt to force-select or unlock it. Inspect its provenance, source datablock and evaluated geometry through read-only APIs. If it cannot be safely accessed, stop and report the exact limitation rather than altering the source.
4. Create at most one disposable working copy for this cycle, following the project's one-original + one-backup policy. Name and tag all derived objects clearly as staging/guide/prototype; never confuse them with the protected source film.
5. No save/export/promotion through a global Mixar save. Follow the Unity project's scoped persistence contract: staging → independent reopen/verification → atomic commit only after every required receipt passes. Keep export/release HOLD.

## B. Mandatory new method — MWBS skin-film tailoring / digital alfaiataria
The garment workflow must use the existing wireframe film as the anatomical tailor's mannequin. Do not start by generating a finished garment, primitive shapes, disconnected plates, or a generic body replacement.

### B1. Read-only discovery and source binding
1. Identify the exact character, skin surface and over-skin wireframe film in the active project scene. Record object/datablock identity, topology, transforms, modifiers, visibility/selection restrictions and source hashes without changing them.
2. Determine whether the visible film is a real mesh, a derived/evaluated mesh, a point/edge overlay, or another display representation. The screenshot alone is not proof of editable topology. Use the actual project Brain instructions and live scene evidence.
3. Bind the garment task to the film's anatomical coordinates and landmarks (neck, shoulder, axilla/cava, chest, waist, hip, crotch/gusset, elbow, knee, wrist/ankle as relevant). Preserve a stable mapping to the original skin. Do not assume vertex indices match between unrelated meshes; verify correspondence.

### B2. Controlled tailor's working surface
1. Preserve the original film exactly as the zero-offset skin reference.
2. Derive one editable working guide from its evaluated surface, without changing the original. The working guide may be offset outward along verified local surface normals to represent fabric clearance.
3. Clearance is a measured, region/material-specific normal offset in millimetres, not a global object scale. Begin with a conservative configurable test value, measure actual skin-to-guide distances, and calibrate by garment region, fabric thickness, fit and pose. Do not assume one clearance value is correct everywhere.
4. Keep transforms and anatomical registration stable. Do not enlarge the entire character or globally scale the body/film. If normals, correspondence or local offset are unreliable, stop and diagnose before drawing patterns.

### B3. Pattern drafting directly on the surface
1. Draft garment construction lines and panel boundaries over the offset working guide, following the anatomical film and intended seam paths. Treat this as digital pattern drafting/alfaiataria: front, back, side, sleeve, gusset and accessory regions are defined by measured boundaries and seam correspondence, not guessed boxes.
2. Start with a face-free connected wireframe guide on the skin/clearance surface. Use explicit landmarks, edge flow and named boundary loops. Keep the topology legible and inspectable.
3. Panels may be planned as pattern regions, but the garment's final surface must be assembled into the same connected garment mesh by shared vertices, bridging/quad extrusion and verified seam joins. Do not leave overlapping disconnected panels or merely joined objects as the final garment.
4. Record seam pairs and boundary-loop correspondence. Check loop order, monotonic coordinates where applicable, normals and winding before bridging; reject flipped/inverted quads rather than hiding them with smoothing.
5. Preserve openings intentionally (neck, cuffs, waist/hem, leg openings, etc.) and label them as intended boundaries. No loose vertices, duplicate edges, accidental holes or untracked components.

### B4. Fabric surface, thickness and fit
1. Only after the face-free guide passes multiview review, fill/bridge/extrude the SAME garment guide object into quad fabric. Preserve shared topology and the original skin-film reference.
2. Apply material-specific drape/cloth behavior only after the surface topology is sound. The garment should acquire body shape through the surface guide, gravity, fit and verified collision constraints—not by sculpting anatomy into the clothing.
3. Evaluate body-to-garment clearance at vertices, edge midpoints and face samples on the evaluated garment, including modifier/armature results. Test garment self-intersection separately with BVH face-pair checks; exclude only truly adjacent faces sharing vertices/edges.
4. Add thickness only after the zero-thickness surface passes. Measure the evaluated shell, Solidify miter/normal behavior and shell self-intersections. Do not treat a successful vertex-only test as proof that faces do not intersect.
5. Keep the current 3.5 mm Solidify and offset 0 for the existing sweater/pants correction task unless a measured, documented test demonstrates why a local alternative is required. Do not silently change these values or inflate clearance globally.
6. If the new tailor-guide process is being trialled on a garment, isolate that trial from the existing sweater/pants meshes and compare it against the protected skin-film reference. Do not replace the current production/staging garment meshes with an unvalidated prototype.

### B5. First controlled validation
1. Demonstrate the method on one small, representative garment region or one simple garment in a disposable test copy before generalizing it to every garment. Prefer a low-risk torso garment test with clear front/back/side/sleeve boundaries.
2. Deliver the protected original film and the derived working guide side-by-side, with measured normal-offset distances and clear front/side/rear/three-quarter close-ups.
3. Show the face-free pattern wireframe first; then show the same object after conversion to quads. Prove object/datablock continuity and shared topology rather than relying on names alone.
4. Validate fit in the neutral/T pose and the relevant movement poses. Include shoulder/cava, axilla, elbow, waist/hip, gusset and knee where applicable. Report body collisions, self-intersections, clearance distribution, topology, intended openings and any unresolved limitation.
5. This is a method-validation gate, not approval of the garment or release. No Unity export until all independent geometry, animation, visual and scoped-save gates pass.

## B6. MWBS SMART CUT — pattern engineering and piece-specific cutting algorithm

Smart Cut is a new orchestration/engineering layer inside the existing Garment Forge. It is NOT a second garment add-on, a parallel scanner, or a replacement for the existing connected-mesh builder. Reuse the existing modules below after inspecting their source and validating their runtime; do not assume that a file on disk is active or production-ready.

### B6.1 Existing modules that MUST be assessed and reused where applicable
- `body_analyzer.py` — existing BVH cross-section sampler. Its current implementation explicitly labels samples `SCAN_RAY_INFERRED`, assumes Z-up/metres and does not provide reliable anatomical landmarks. Smart Cut must extend/adapter-wrap this contract rather than treating inferred points as measured landmarks.
- `connected_tshirt_builder.py` (V296) — existing connected T-shirt prototype with sleeve branches. It is fixed to 64 segments / 29 torso rows, Z-up, metres, T-pose, and explicitly has no 2D image interpreter. Do not generalize its hard-coded indices as a universal garment pattern.
- `extrusion_garment_builder.py` (V295) — existing ordered-loop to connected quad-surface topology engine. It is not a reference-image interpreter, pattern drafter or complete garment generator. Feed it validated loops only.
- `fabric_drape_fit.py` (V297) — existing fabric-first fitting and Cloth staging helper. It requires an independent staging garment/collider and a verified scan coordinate frame; its own documentation says it does not guarantee triangle-level nonpenetration.
- `collision_solver.py` (V295) — existing triangle-pair overlap counter only; it does not calculate signed penetration depth or solve collisions. Extend/replace only after documenting compatibility and tests.
- `topology_validator.py` (V295) — existing connected-component, loose-vertex, degenerate-face and boundary/non-manifold inspection. Preserve intentional openings as named/allowed boundary loops.
- `animated_cloth_and_connected_trims.py` (V298) — staged helper for connected edge trims and animated Cloth; currently assumes a specific 1,952-vertex V296 topology, an independent test rig/collider, and has self-collision disabled. Do not apply to arbitrary garment topology or claim self-collision coverage.
- Also inspect `airframe_builder.py`, the canonical installed `blender_addon/garment_forge` package and its registration/entry points. Keep the existing addon and its public API as the integration owner. The experimental addon folder must not replace the installed package or alter its registration blindly.

### B6.2 Smart Cut pipeline — required stages
1. **Input/provenance:** consume the protected skin-film reference, validated body-local coordinate frame, landmarks with confidence, garment category, supplied reference views, size/fit intent and fabric profile. Record observed vs inferred values separately. A single front image must never be treated as proof of unseen back/side construction.
2. **Pattern topology:** derive named panels and boundaries for the selected garment. Every boundary must have a semantic role (seam, fold, opening, hem, cuff, neckline, gusset, dart, etc.). Build panel adjacency and seam-pair graph before surface construction.
3. **3D-to-2D pattern development:** create a 2D pattern representation from each 3D panel using a distortion-minimizing flattening method appropriate to the material. Record area change, edge-length error, angular distortion and local strain. If the panel is not developable within the fabric's permitted stretch, subdivide/re-draft or HOLD; never silently flatten with unbounded distortion.
4. **Cut geometry:** calculate cutting lines from stitch/seam lines plus configurable seam allowance, corner treatment, notches, drill/registration marks, darts, pleats and hems. Distinguish seam line from cut line. Preserve intended openings and ensure paired notches and orientation are consistent.
5. **Fabric/grain intelligence:** store warp/weft or knit course/wale directions, anisotropic stretch and recovery, thickness, mass/area, bending/shear behavior, shrinkage allowance and permitted bias. Align each panel grainline to the material profile; do not rotate panels freely merely to improve nesting if grain constraints would be violated.
6. **Seam engineering:** pair boundaries by semantic identity and geometry; compare arc lengths, orientation, curvature and notch positions. Apply controlled ease distribution only where the garment construction permits it. Reject unmatched or reversed seams; do not force-join unequal loops by arbitrary vertex index.
7. **Marker/nesting optimization:** after 2D patterns pass distortion and seam gates, arrange cut pieces on a defined fabric width with grain constraints, rotation rules, spacing/kerf allowance and waste metrics. Report marker efficiency and unused area. This stage is a cutting-layout optimizer, not a substitute for pattern correctness.
8. **3D reconstruction and assembly:** send approved 3D guide loops to the existing V295 extrusion/topology engine. Build the final connected garment from the same face-free guide object according to the P0 wireframe continuity rule. Panel graph and 2D cut pattern must retain provenance links to the resulting 3D regions.
9. **Fit/material iteration:** apply the existing V297 fabric-first drape helper only on a disposable, independently rigged/collided stage after topology passes. Recompute fit and pattern ease from measured results; never modify the body/skin film to make the garment pass.
10. **Independent validation:** use V295 topology checks plus a robust evaluated-mesh BVH pipeline for garment↔body and garment↔garment/self-intersection. Report signed clearance/penetration, face-pair intersections excluding only truly adjacent faces, shell intersections after thickness, and results across neutral/T and movement poses. A count-only overlap helper is not a complete collision solver.
11. **Output:** deliver editable 2D pattern pieces (SVG/DXF or documented equivalent), 3D connected garment mesh, seam/landmark manifest, fabric profile, cut layout, distortion report, topology report, pose/collision QA and deterministic run receipts. Unity receives only the approved export package; do not move pattern-generation logic into Unity unless a separately approved runtime requirement exists.

### B6.3 Piece-specific pattern strategies
- **T-shirt (first pilot):** front/back torso panels, neckline, shoulder seams, armhole/cava, sleeve cap and sleeve tube, side seams, hem and cuffs. Use the V296 connected T-shirt as a topology/branching reference only; its no-reference and fixed-index assumptions must be removed or explicitly adapted. Preserve the user's rule that the fabric must not contain sculpted anatomy; chest shape comes from supported fabric/drape, not modeled anatomy.
- **Pants:** front/back leg panels, rise, crotch curve, inseam/outseam, waistband, pocket and knee shaping; gusset geometry and seam-length matching are high-priority validation zones.
- **Jacket/coat:** layered front/back, collar/lapel, sleeve head, placket, facing, lining and reinforcement pieces with thickness/turn-of-cloth allowances.
- **Dress/skirt:** waist/hip ease, dart/pleat intake, panel flare and gravity/drape; distinguish bias panels from straight-grain panels.
- **Gloves/boots/accessories:** separate specialized topology profiles for fingers/joints or multi-layer curved shells; do not force them through the T-shirt template.

### B6.4 T-shirt pilot acceptance gates
- A complete trace from body/film provenance → named 3D guide loops → 2D pattern pieces → seam pairs → cut lines/notches/grainlines → reconstructed connected 3D garment.
- Measured 3D-to-2D distortion within a declared, fabric-specific tolerance; seam-pair length mismatch and ease distribution reported numerically.
- No unintentional open boundaries, disconnected components, loose vertices, duplicate edges, degenerate/inverted faces or non-adjacent self-intersections.
- Eight-view visual review and neutral/T plus arm-raised/lowered and elbow-flex poses, including shoulder/cava, axilla, sleeve cap, side seam and hem.
- Fabric simulation uses a fresh independent cache; no reuse or overwrite of existing V298 caches.
- Deterministic test run twice with matching metrics; preserve all source hashes and scoped-save/reopen receipts.
- If image references, landmarks, fabric parameters or runtime registration are missing, mark the corresponding stage HOLD and state exactly what is missing. Do not invent a "perfect cut" score.

### B6.5 Integration and authorization
1. Before implementation, create/identify the task through the canonical BR_Brain workflow; run the project preflight, inventory, V2 orchestrator/combination plan, and operation gate for each inspect/build/edit action. A planned combo is not an executed PASS.
2. Check the live Mixar session and exact scene binding. The current inspection found the active tab is `CYCLE0006_TESTCOPY_v72`; do not silently rename it or claim it is CYCLE0007. The body is `m_la01.004`; the protected guide is `BODY_WIREFRAME_GUIDE.003`. The guide reports `GUIDE_ONLY_NOT_ANATOMICAL_SCAN`, has 276,437 vertices / 549,476 edges / 273,184 faces and a bounding-box width of 1.585 m, while the body width is 1.183 m. Its topology scan was skipped due to size. These facts require read-only provenance/coordinate/surface correspondence analysis before any algorithm may use it as a garment projection surface. Do not assume it is the old V292 scanner or the earlier `MWBS_SWIMSUIT_SKIN_WIREFRAME`.
3. The body currently reports 17,996 vertices, 17,074 faces and 1,554 non-manifold edges. Preserve this baseline; do not attempt to repair the body as part of garment work.
4. The Unity project’s general `Assets/Scripts` directory was empty in this inspection; `Assets/MWBSBattleRoyale/Scripts` contains game systems but no clothing-specific implementation was identified. Keep garment authoring in the canonical BR_Brain/Garment Forge path and inspect Unity import/asset conventions only at the delivery stage.
5. Do not edit the protected film, body, rig, existing sweater/pants or other scene assets during Smart Cut architecture work. Do not add a new addon, duplicate scanner, second extrusion engine or Unity garment runtime.
6. First deliver a source-level integration map and tests for pure pattern math (loop matching, flattening distortion, seam allowance, notches, grain constraints and nesting). Only then request authorization for a disposable live Mixar pilot. No automatic production registration, no global save and no Unity export.

## C. Existing CYCLE-0006 fitting blockers — retain all
1. Resolve the 3 same-part negative samples in sweater arm-lowered pose (min -0.825 mm), using localized topology/weight correction. Preserve the current improvements elsewhere.
2. Resolve stretch edge sweater 700-701 (2.346x) and pants 318-319 (2.016x) without global smoothing or clearance inflation.
3. Diagnose Solidify miter spikes and 188 deep shell BVH pairs, especially shoulder/upper-arm and elbow folds. Test local crease/clamp/normal/offset strategy and verify actual evaluated shell geometry. Do not just relabel them.
4. Keep 3.5 mm exact Solidify and offset 0; expose precise live values unless a separately documented, measured local test justifies a proposed change. Do not change the baseline silently.
5. Provide matched before/after renders plus clear, non-moiré wireframe close-ups: shoulder/cava, axilla, elbow, gusset, knee. Include full-body six poses.
6. Re-run two deterministic metrics runs and tests; report per-pose clearance distribution, same/cross-part negatives, stretch outliers, base and solidified BVH counts and shell classification.
7. Open exact named CYCLE0007 scene in live Mixar, verify object hashes and original unchanged.

## D. Required delivery package
- Updated source/algorithm references and exact file paths; do not create a duplicate add-on or bypass the existing Garment Forge/Brain architecture.
- Before/after hashes for protected film, skin, rig and existing garments; proof originals were not modified.
- Named object/datablock inventory and measured local offsets in millimetres.
- Pattern wireframe images, quad-surface images, eight-view visual QA where applicable, pose QA and collision/self-intersection reports.
- Deterministic test logs and scoped-save/reopen receipts.
- Explicit PASS / HOLD / FAIL per gate. Missing evidence is HOLD, not PASS.

## E. Release decision
Fitting approval remains separate from method validation. No unintended same-part negatives, bounded stretch, resolved or rigorously explained shell intersections, connected garment topology, valid clearance, zero unintended self-intersections, multiview visual approval and verified scoped persistence are required. No production promotion or Unity export until every applicable gate passes. Preserve all successful CYCLE-0006 corrections and do not weaken thresholds to obtain a pass.

## F. Remote Muse workstation — complete Brain and Unity mirror

The Muse workstation already has its own copies of the project Brain and Unity project. Preserve and maintain a complete, traceable mirror there; do not treat it as an informal or disposable partial copy.

1. **Inventory first:** identify the exact absolute paths, project roots, current Git remotes/branches/commits, dirty/untracked files, Unity project version, addon install path and active Blender/Mixar addon registration on the Muse workstation. Report these before syncing.
2. **Canonical authority:** the GitHub repository and the designated canonical project source remain the authority for shared instructions and approved changes. The Muse workstation is a working mirror. Never overwrite newer local work with an older copy.
3. **Complete mirror:** keep the full `BR_Brain` folder and the full Unity project, including `Assets`, `Packages`, `ProjectSettings`, relevant project metadata, scripts, addon sources, test fixtures and documentation. Preserve required `.meta` files and GUID relationships. Do not copy transient caches/build outputs unless the project workflow explicitly requires them.
4. **Safe synchronization:** before any pull/copy, create a dated backup or snapshot and record source/target manifests (relative path, size, SHA-256 where practical). Compare both directions. Never use blind mirror flags that delete destination-only files. Resolve conflicts explicitly and retain a conflict report.
5. **Bidirectional discipline:** changes made on the Muse workstation must be committed/published to the designated repository or returned as a reviewable patch with hashes and evidence. Changes from the canonical source must then be pulled into the Muse mirror. No silent divergence.
6. **Unity integrity:** after sync, verify project version and package manifest/lock consistency, preserve asset GUIDs, confirm the project opens, and inspect Unity Console for new errors. Do not regenerate or replace project settings as a shortcut.
7. **Addon integrity:** verify the canonical Garment Forge addon files and installed addon copy against hashes. Do not create a second addon or overwrite an active install without a backup, registration check and explicit operation gate.
8. **Acceptance receipt:** report exact roots, branch/commit on each side, sync direction, changed/new/conflicting files, backup location, manifest hashes, Unity open/console result and addon registration result. If any root cannot be verified, mark HOLD and ask for the exact path; never guess it.
9. **Scope:** this mirror-maintenance requirement does not authorize production promotion, global Mixar save, modification of protected body/wireframe objects, or Unity export. CYCLE-0007 implementation remains isolated until its separate gates pass.

