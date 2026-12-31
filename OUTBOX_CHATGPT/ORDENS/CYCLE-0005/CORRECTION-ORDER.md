# CYCLE-0005 — CORRECTION ORDER
Parent audit: `OUTBOX_CHATGPT/ORDENS/CYCLE-0004/AUDIT-RESULT.md`
Status: CYCLE-0004 accepted as reproducible partial delivery; fitting remains HOLD.

## Main objective
Fix actual garment geometry and deformation. Do not spend this cycle only improving the scanner. Work on a disposable copy and preserve original source file and production meshes.

## Priorities
1. Sweater shoulder/cava and elbow: correct topology, deformation and weights; remove visible creases/spikes and deep penetration.
2. Pants gusset/crotch and knee: rebuild deformation so the squat/knee poses do not create pointed folds or penetration.
3. Arm lowered: resolve sweater and pants deep body intersections; distinguish intended contact from true penetration, but do not relabel deep overlap as contact.
4. Maintain quad-dominant topology; local triangles are acceptable only where justified. Do not triangulate the entire garment as a shortcut.
5. Evaluate garment construction using actual body surface clearance and the exact Solidify modifier. Keep UNKNOWN for uncertain sign.

## Required workflow
- Create `homem-human-v72-blueprint-fit_CYCLE0005_TESTCOPY.blend`.
- Preserve and record original SHA-256; all production source meshes must remain unchanged.
- Open a separate, named Mixar scene populated from the exact test copy; record session, object names, mesh hashes and precise bpy Solidify values.
- Make geometry/weight corrections only in the disposable copy.
- Render before/after with identical camera, pose, lighting, framing and materials. Include wireframe overlay close-ups of shoulder/cava, elbow, gusset and knee, plus full-body views for all six poses.
- Re-run rest, raised arm, flexed elbow, lowered arm, flexed knee and squat.
- Deliver two reproducible JSON runs, tests, source diffs, exact hashes, test logs and evidence manifest.

## Acceptance gates
- No unintended negative garment-to-body clearance samples. Any expected contact must be shallow, cross-part and individually reported.
- No deep penetration at shoulder/cava, elbow, lowered arm, gusset or knee.
- Edge stretch outliers must be resolved or explicitly justified with a region-specific bound; do not accept >2x as a generic pass.
- Before/after evidence must show actual visible improvement under identical render conditions.
- Scanner tests must remain green; no weakening of thresholds or hiding UNKNOWN.
- Do not mark fitting approved or promote to production unless all pose and region gates pass.
