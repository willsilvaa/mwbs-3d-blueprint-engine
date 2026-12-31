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
