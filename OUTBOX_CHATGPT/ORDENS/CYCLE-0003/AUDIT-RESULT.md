# AUDIT RESULT — CYCLE-0003
Date: 2026-12-31
Audited commit: a96219888e110103ec384b3b8ff1e9083cd73cd4
Decision: **HOLD — scanner progress accepted; fitting/geometry not approved.**

## Evidence reviewed
- DELIVERY.md, scanner source, fitting validator, test source, reproduction notes, run1 metrics, run1 log, test-output, image manifest and three close-up JPEGs.
- Test output: CYCLE0003_TESTS_OK 7/7 and REPRODUCIBLE_OK.
- Run1/run2 are reported reproducible for the same file and poses. This supports repeatability of this measurement run, not physical correctness of the sign or fit.
- CYCLE-0003 headless audit reports the original v72 file hash unchanged and production geometry hashes unchanged. No automatic production mesh edits were reported.
- Visual evidence reviewed: shoulder/cava close-up, elbow close-up and squat/gusset close-up. They show visible surface artifacts/creases and pointed/open-looking geometry at the shoulder/arm and gusset. These are consistent with the HOLD described by Muse.

## Accepted improvements
1. Solidify thickness and offset are read from the measured object in the test copy; JSON/modifier divergence has a failing assertion. In the CYCLE-0003 copy, both garments are 3.5 mm, offset 0.
2. Unsigned distance is separated from sign. Near-boundary, near-tangent and parity-disagreement samples can become UNKNOWN.
3. Triangles and ngons are reported honestly; suéter is not mislabeled quad-integral.
4. Six poses are measured, including arm raised, elbow flexed, arm lowered, knee flexed and squat.
5. The test copy and original-preservation approach are non-destructive.

## Blocking findings
### A. Live Mixar object mismatch remains
The connected Mixar session still exposes scene CYCLE0002_AUDIT_v72_TESTCOPY, not a CYCLE-0003 scene. Direct object inspection in that live session reports Solidify thickness **0.004 m (4.0 mm)** on both .002 garment objects. The CYCLE-0003 headless copy/JSON reports **3.5 mm**. Muse's explanation that these are different object identities is plausible, but it means the CYCLE-0003 copy has not been independently verified in the connected live Mixar session. Do not treat the 3.5 mm result as proof that the live .002 objects were corrected. A new, identifiable CYCLE-0003 test scene must be opened in Mixar for direct verification.

### B. Fit remains physically unacceptable
CYCLE-0003 reports persistent intersections:
- Suéter: 81 base / 167 solidified BVH pairs at rest; 239 / 501 at flexed elbow; 479 / 962 with arm lowered; 92 / 204 in squat.
- Calça: 290 / 543 at arm lowered; 20 / 100 knee flexed; 59 / 269 in squat.
- Known negative clearances include suéter -30.112 mm (arm lowered), -19.190 mm (elbow flexed), and calça -15.059 mm (arm lowered).
These are not cosmetic-only warnings. Fitting remains HOLD.

### C. Signed-distance confidence is still insufficient
The report itself shows substantial disagreement in controlled parity samples: at +20 mm, 54 disagreements and 54 unknown out of 462; at +3 mm, 36 disagreements and 100 unknown; at -20 mm, 107 disagreements and 58 unknown. The body has 1,554 boundary edges and 463 opposite-normal adjacent pairs. UNKNOWN gating is a useful safety improvement, but the sign cannot be used as a production-grade fitting oracle yet.

### D. Topology is not quad-integral
- Suéter: 1,220 quads, 61 tris, 47 ngons. Concentration includes 13 ngons at shoulder, 14 at upper arm and 6 at elbow.
- Calça: 1,318 quads, 2 tris at gusset.
No quad-integral approval.

### E. Loop classifier claims need tighter wording and stronger algorithm
The source implements a global **greedy** assignment over sorted loop/landmark pairs, not a globally optimal bipartite assignment. Also, normalize_point() is defined but not used by loop_match_cost(); the actual positional term is Euclidean distance divided by body height, while the dimension term uses expected diagonal. This is scale-normalized in part, but is not the bbox-coordinate normalization described in the delivery. Tests should include adversarial cases where greedy assignment differs from optimal matching, translated/rotated bodies, and missing/duplicated landmarks.

## Verification boundary
The CYCLE-0003 render files were reviewed as delivered evidence. The connected live Mixar scene is still the CYCLE-0002 test copy; therefore no claim is made that the CYCLE-0003 .blend was opened and visually inspected in the live Mixar UI. Direct live Mixar inspection confirmed the 4.0 mm Solidify values on the currently open .002 objects.

## Decision
**HOLD.** Accept CYCLE-0003 as a measurement/diagnostic improvement only. Do not promote its scanner output or garment meshes to production and do not call the fitting solved.

Next cycle: CYCLE-0004 must deliver a named CYCLE-0004 test scene opened in the connected Mixar session, establish exact object identity and modifier values, and focus on shoulder/cava/elbow and gusset/pose geometry correction in an isolated copy. Preserve original files and production meshes. Re-run all six poses and report before/after geometry, intersections, clearance distributions and close-up evidence. Keep the scanner's UNKNOWN safeguards; do not weaken thresholds to make the report pass.
