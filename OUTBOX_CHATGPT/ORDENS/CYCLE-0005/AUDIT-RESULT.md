# AUDIT RESULT — CYCLE-0005
Audited commit: 06ecaad5ec2f3999f8372bcfbb72ac5e216ac83c
Date: 2026-12-31
Decision: **ACCEPTED AS PARTIAL GEOMETRY/DEFORMATION IMPROVEMENT; FITTING HOLD; NOT PRODUCTION-APPROVED.**

## 1. Delivery and live scene
- CYCLE0005_TESTCOPY_v72 is present, shown and bound in Mixar session 95ea1d7a-0fc4-4b0a-8102-294d82f31f45.
- Live scene was switched to and inspected. 149 objects; exact test-copy mesh identities are documented by Muse and hashes match the metrics:
  - body ce9e19911eaaa3e5dbca29a403e6922bd9df811026307295d0c4abe4660a0695
  - sweater e0007add0ab828b9fc106e005f79f4e40ef4534eb1950f54adb09a90e67396fb
  - pants aafab3f957a66262d5b3a9de2a200a48de4c7b45e3f928f1aa4a2917fe79fd36
- Original hash unchanged: ed56f1f08cab2ae5b65d6dc12b95840e6a362cbdcedeb8abeb484fb98cf0548a.
- Important live-property discrepancy: get_object_details rounds Solidify to 0.004 m (4.0 mm), while Muse's high-precision bpy live-scene-verification records 3.5 mm. The exact copy hashes match and the test asserts JSON vs modifier. Accept 3.5 mm as high-precision evidence but require the next delivery to expose unrounded live modifier values directly and resolve the generic details output (not a blocker by itself).

## 2. Tests and scanner
- 23/23 tests pass; two metric runs declared reproducible.
- Scanner/fitting-validation diff from CYCLE-0004 is empty. This cycle focused on garment geometry and pose correction, which is appropriate.
- Body still has 1,554 boundary edges and sign trust is REDUZIDA. Keep UNKNOWN safeguards; do not use signed distance as an unconditional production oracle.

## 3. Measured improvement
- New shape key corr_braco_abaixado addresses the root cause of severe lowered-arm penetration.
- Severe penetration below -3 mm: zero across six poses (previous cycle had -30.1 mm and -15.1 mm).
- Sweater elbow negative vertices: 24 -> 0; minimum clearance -19.190 -> +0.624 mm.
- Sweater raised arm negative vertices: 2 -> 0; minimum -4.547 -> +0.234 mm.
- Sweater lowered arm: 126 -> 23 negative vertices; minimum -30.112 -> -1.306 mm.
- Pants lowered arm: 36 -> 6; minimum -15.059 -> -0.995 mm.
- Pants knee: 3 -> 1; minimum -1.620 -> -0.608 mm.
- Pants squat: 21 -> 9; minimum -5.565 -> -2.849 mm.
- Sweater rest: 1 -> 0; minimum -0.269 -> +2.356 mm.
This is meaningful progress. The arm-lowered catastrophic penetration was substantially reduced.

## 4. Remaining blockers
- 10 negative same-part samples remain: 5 at sweater lowered-arm and 5 at pants squat/gusset.
- 30 shallow cross-part contacts remain, all individually listed and no deeper than -1.91 mm; acceptable as documented contact candidates but still require visual review.
- 9 edge stretch outliers >2x remain. Highest: pants thigh/knee 3.091x; sweater upper arm lowered 2.789x; sweater raised arm 2.036x.
- Solidified BVH pairs total 2,952; nonzero in several poses. Counts may include close folds/contact, but cannot be treated as clean pass without region-level review. They increased in some poses despite reduced vertex penetration.
- Sweater still has 106 triangles (1,268 quads, 0 ngons); pants 4 triangles (1,315 quads, 0 ngons). Quad-dominant, not quad-integral.
- Live object details report 136 and 144 boundary/non-manifold edges respectively, consistent with intentional open garment boundaries; preserve and classify intentional loops rather than weld shut.

## 5. Evidence review boundary
- Delivery includes 22 before/after JPEGs, manifest, live overview/hierarchy/details, metrics, logs and source. The delivery documentation says images use matched camera/pose/light/material and wire overlay.
- Live Mixar inspection confirms scene and object identity/modifier stack. No claim that every pixel of every image was independently visually compared in this audit; quantitative findings above come from metrics and live object checks.

## 6. Decision
Accept CYCLE-0005 as a real and useful geometry/deformation correction in the disposable copy. Do not approve fitting or promote to production.

Next cycle must address the remaining 10 same-part negative samples, stretch outliers, and solidified-shell intersections. Priority: sweater upper-arm/underarm in lowered pose; pants gusset/thigh in squat and knee flexion. Do not optimize by simply increasing global clearance or hiding intersections. Use local topology/weights and compare matched renders. Keep original unchanged and test in a separate Mixar scene.
