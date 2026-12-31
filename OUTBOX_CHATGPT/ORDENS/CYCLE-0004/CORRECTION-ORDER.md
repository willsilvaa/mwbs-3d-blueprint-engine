# CYCLE-0004 — CORRECTION ORDER
Status: required next cycle after CYCLE-0003 HOLD.

## Objective
Correct the actual garment geometry and deformation failures, not merely improve the scanner. Work only in a disposable test copy. Preserve the original v72 file and all production meshes.

## Mandatory setup and identity
1. Create a clearly named test scene/file: homem-human-v72-blueprint-fit_CYCLE0004_TESTCOPY.blend.
2. Open that exact copy as a separate scene tab in the connected Mixar desktop session. Record scene name, session identity, source file hash, copy hash, object names and mesh hashes.
3. Do not report the live .002 garment objects as 3.5 mm: the currently connected CYCLE0002 test scene directly reports Solidify 0.004 m (4.0 mm). Reconcile object identity before measurement. Read Solidify thickness and offset from the exact object being measured and show the live Mixar values in the report.

## Geometry priorities
1. Shoulder/cava and upper arm: remove skin protrusions, spikes, folds and pinching in raised-arm and elbow-flexed poses.
2. Elbow: eliminate the sharp spike/crease and shell intersections through flexion.
3. Gusset/crotch and knee: remove pointed tears/spikes and intersections in squat and knee-flexed poses.
4. Arm lowered: investigate the severe garment/body overlaps, including arm/hand contact with trousers. Separate intended body-to-garment contact from actual self/garment penetration; document the rule and keep raw overlap counts.
5. Inspect body normals and boundary defects. Do not conceal uncertainty or force signed distances to pass.

## Topology requirements
- Do not triangulate the entire garment as a shortcut.
- Rebuild local edge flow around shoulder/cava/elbow and gusset to eliminate ngons and unnecessary tris where feasible.
- Keep garment surfaces continuous and manifold where the design requires it; document intentional openings separately.
- Provide per-region quad/tri/ngon counts, boundary loops, non-manifold edges and normal consistency before/after.

## Scanner/classifier requirements
- Keep unsigned distance separate from signed classification and preserve UNKNOWN.
- Correct the documentation: current loop assignment is global greedy, not globally optimal; bbox-normalization helper is currently unused in loop_match_cost().
- Either implement a true minimum-cost one-to-one assignment and actual bbox/height normalized coordinates, or describe the current method accurately and prove its limits with adversarial tests.
- Test scale, translation, orientation, duplicate loops, missing landmarks and ambiguous loops.

## Pose validation
Re-evaluate rest, arm raised, elbow flexed, arm lowered, knee flexed and squat. Report min/median/p5/p95/max clearance, known negative-clearance vertices, base and solidified BVH pairs, and per-region breakdown. Do not claim fitting approval while intersections remain.

## Evidence and acceptance
- Deliver source diff, exact reproduction commands, test output, two reproducible metric JSONs, source/copy hashes and 10 or more close-up/whole-body images.
- Include live Mixar scene overview, hierarchy, object details and screenshots captured from the exact CYCLE-0004 test scene.
- Show before/after shoulder/cava, elbow, gusset and knee, with pose names.
- Keep the original source hash unchanged and production geometry hashes unchanged.
- No production promotion, no destructive edits, and no weakened thresholds.
- Mark READY_FOR_AUDIT only when the exact test scene is open in live Mixar and evidence is complete. Fitting approval remains separate and requires all pose/region gates to pass.
