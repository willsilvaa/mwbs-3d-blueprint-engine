# CYCLE-0006 — CORRECTION ORDER
Parent: OUTBOX_CHATGPT/ORDENS/CYCLE-0005/AUDIT-RESULT.md
Status: CYCLE-0005 accepted as partial improvement; fitting remains HOLD.

## Objective
Finish localized garment deformation and shell clearance. No production promotion. Work only on a disposable copy of the original v72.

## Priority defects
1. Sweater upper-arm/underarm in lowered-arm pose: 23 negative samples remain, min -1.306 mm; two edge stretches >2x, max 2.789x.
2. Pants gusset/thigh in squat: 5 same-part negative samples within the 9 total negative vertices, min -2.849 mm; inspect folds and shell intersections.
3. Pants thigh/knee in knee flexion: 6 edges >2x, max 3.091x; 1 negative sample remains.
4. Solidified shell: 2,952 BVH pairs total; determine which are genuine intersections vs adjacent/contacting folded shell. Report per region and pose with visual evidence.
5. Verify exact live Solidify thickness at high precision; generic object-details output currently rounds 0.0035 m to 0.004 m.

## Required
- Create CYCLE0006_TESTCOPY_v72 from original; record SHA-256 and exact object/mesh hashes.
- Open separate named Mixar scene and inspect actual copy.
- Rebuild local topology/weights only where measured. Do not globally inflate clearance or weaken scanner gates.
- Re-run six poses and provide per-pose min/p5/median/p95/max clearance, same-part/cross-part negative samples, stretch outliers and base/solidified BVH counts.
- Preserve intentional openings and document them separately; do not weld garment boundaries closed.
- Provide matched before/after whole-body and wireframe closeups of lowered arm, underarm, elbow, gusset and knee.
- Tests and two metric runs must be reproducible. Preserve original file hash and production meshes.
- READY_FOR_AUDIT is delivery status only. Fitting approval requires no unintended same-part negative clearance, acceptable stretch and resolved/understood shell intersections across all poses.
