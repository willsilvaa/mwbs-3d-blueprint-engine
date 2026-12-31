# AUDIT RESULT — CYCLE-0006
Audited commit: 209ed733ad01cb1de3487d82aa1cecafad8932b6
Decision: ACCEPTED AS PARTIAL FITTING IMPROVEMENT; FITTING HOLD; NOT PRODUCTION APPROVED.

## Verified
- Exact CYCLE0006_TESTCOPY_v72 scene shown and inspected live in Mixar, session 742b2b5c-e24b-49fe-a0dd-f313daddcedb, 149 objects.
- Exact mesh hashes match run2: body ce9e19911eaaa3e5dbca29a403e6922bd9df811026307295d0c4abe4660a0695; sweater 9eb7429446452b4167263a8c505ae85ec7dda4690fa1589bf34573eed4fa23ae; pants d3e5b22eb906213596a5fcb265b82c553911fe1de6ccd17ab1a09e5f699c9c58.
- Original source SHA-256 unchanged: ed56f1f08cab2ae5b65d6dc12b95840e6a362cbdcedeb8abeb484fb98cf0548a.
- High-precision live bpy Solidify: 3.500000108 mm, offset 0, both garments. Generic details rounds to 0.004 m; not the precise value.
- Tests 33/33 PASS; reproducible run1/run2.
- No deep penetrations below -3 mm. The prior arm-lowered sweater negatives 23→4; pants arm-lowered 6→2; pants squat 9→0; pants knee 1→0; sweater squat 1→0. Meaningful localized improvement.
- Original openings preserved; no ngons. Sweater 1268 quads/106 tris; pants 1315 quads/4 tris.

## Remaining blockers
- 3 same-part negative samples remain, all sweater arm-lowered; min clearance -0.825 mm.
- 2 cross-part shallow contact samples remain on pants arm-lowered, min -0.089 mm; classify as expected contact but document.
- 2 edges >2x remain: sweater upper arm 700-701 2.346x; pants hip 318-319 2.016x.
- Solidified BVH still 2,922 pairs (1,209 base); 188 classified deep shell pairs and 81 shallow; 2,653 adjacent/contact candidates. Classification is useful but does not erase shell intersections. Deep shell spikes persist at shoulder/elbow folds.
- Scanner and fitting source diffs are empty vs CYCLE-0005; this cycle's gains are local geometry/shape-key changes, not scanner algorithm changes.
- Wireframe overlay is described as fine moire in delivery. Next evidence should provide clean, legible close-up wireframe with no moire and exact camera matching.

## Decision
Accept as reproducible, verified partial improvement. Do not approve fitting or promote to production. Next cycle focus only on 3 remaining same-part sweater samples, 2 stretch outliers, and Solidify miter spikes/shell intersections. Keep successful gusset and knee corrections intact. No global inflation or weakened thresholds.
