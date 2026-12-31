# AUDIT RESULT — CYCLE-0004
Audited commit: 9f77ee6b61a40f063383124db660166d91a2e202
Decision: **READY_FOR_AUDIT accepted as delivery status; fitting remains HOLD / not approved.**
Audit performed 2026-12-31 (-03), including live Mixar scene switch, object inspection, metrics, source diffs, tests and image evidence.

## 1. Delivery integrity and live Mixar verification

- Original source SHA-256 declared before/after: `ed56f1f08cab2ae5b65d6dc12b95840e6a362cbdcedeb8abeb484fb98cf0548a`, unchanged according to Muse evidence.
- Disposable copy final SHA-256: `a12722ac11495fc444e45cf72fda98405a1d0d5fb836906c33a212defeb98d75`.
- Exact separate Mixar scene `CYCLE0004_TESTCOPY_v72`, session `5b4f6af1-8be5-4048-8da6-44ba822fc1d1`, switched and bound successfully in this audit.
- Live scene overview: 149 objects, 118 mesh objects; exact garment objects present as `GF_homem_roupa_sueter.003` and `GF_homem_roupa_calca.003`.
- Live mesh hashes match Muse's exact-copy evidence:
  - body `ce9e19911eaaa3e5dbca29a403e6922bd9df811026307295d0c4abe4660a0695`
  - sweater `b315f18da93f94f289f5b596842efe7e73779a89e73d6b954785258e562bb727`
  - pants `113d15a20c2ecd336d96434443d33783bfa314269864ea798f55968de5161cc6`
- Live Mixar get_object_details rounds Solidify 0.0035 m to 0.004 m (3 decimal places). The more precise live-scene-verification.json records exact bpy values **3.5 mm, offset 0.0** for both garments. Accept the 3.5 mm value based on exact-copy identity/hash and high-precision bpy evidence, not the rounded UI property.
- The live session's body and clothing objects have expected counts. Sweater 1,387 vertices / 1,374 faces (1,268 quads, 106 tris, 0 ngons); pants 1,390 vertices / 1,320 faces (1,318 quads, 2 tris, 0 ngons).

## 2. Tests and scanner

- CYCLE-0004 tests: **23/23 PASS**, `REPRODUCIBLE_OK`.
- DP exact one-to-one loop assignment, bbox term actually used, duplicate/missing/ambiguous loops become UNKNOWN, contact vs penetration separated. Source diff and adversarial tests support these changes.
- This is a useful scanner/diagnostic improvement. It does not make the signed-distance oracle production-grade: the body remains open with 1,554 boundary edges and reduced sign trust; controlled parity disagreements/UNKNOWN remain. Preserve UNKNOWN and never force uncertain points to pass.

## 3. Geometry changes — partial success only

- Two incorrect sweater shape keys `corr_joelho` and `corr_agachamento` were zeroed; the shoulder spike caused by those keys was reduced in knee/squat metrics.
- Ngons on sweater reduced from 47 to 0 by splitting to quads+tris; no global triangulation. Final sweater topology 1,268 quads / 106 tris / 0 ngons. Pants 1,318 quads / 2 tris / 0 ngons.
- The correction is not a full fitting fix. In the six-pose results:
  - sweater, elbow flexed: minimum clearance **−19.184 mm**, 24 negative vertices;
  - sweater, arm lowered: **−30.112 mm**, 126 negative vertices;
  - pants, arm lowered: **−15.059 mm**, 36 negative vertices;
  - pants, squat: **−5.565 mm**, 21 negative vertices;
  - pants, knee flexed: **−1.620 mm**, 3 negative vertices;
  - sweater, raised arm: **−6.349 mm**, 3 negative vertices.
- The arm-lowered overlap is explicitly classified with 104 sweater penetration samples and 28 pants penetration samples; it is not merely expected contact.
- Sweater shoulder/cava raised pose still has edge stretch max 4.537x. Pants knee pose has edge stretch max 10.992x. The elbow and gusset defects remain visually apparent in the delivered close-ups.
- In the delivered close-up images, the shoulder/cava and elbow before/after renderings show little perceptible visual improvement; the gusset after image still shows obvious pointed/spiking geometry. Do not describe these regions as corrected.

## 4. Evidence caveat

The scene opened live is a separate Mixar scene populated by appending the exact 147 objects from the disposable file because the sandbox blocked open_mainfile. This is transparently documented and accepted as a reasonable live inspection workaround: object mesh hashes match the audited copy. The file was not saved from the live tab. Original and disposable-copy hashes are reported unchanged after the live inspection.

## 5. Decision

**Accept CYCLE-0004 as a completed, reproducible diagnostic and partial geometry-correction delivery. Do not approve garment fitting, do not promote the copy to production, and do not claim the target skin-adjacent wireframe/garment quality has been achieved.**

CYCLE-0005 should focus on actual garment construction and deformation:
1. Rebuild shoulder/cava and elbow transitions with continuous quad-dominant flow and corrected weights; verify the six poses.
2. Rebuild gusset and knee deformation, not merely split ngons or tune the scanner.
3. Diagnose arm-lowered body-part/garment overlaps and remove the deep penetrations.
4. Produce visually matched before/after renders with identical camera, pose, lighting, framing and material; include wireframe overlay and close-ups.
5. Report per-pose negative vertices, minimum clearance, BVH pairs and edge stretch; acceptance must require zero unintended penetrations and bounded stretch, with any intentional contact explicitly documented.
6. Keep the original hash unchanged and work only on a disposable CYCLE-0005 copy.
