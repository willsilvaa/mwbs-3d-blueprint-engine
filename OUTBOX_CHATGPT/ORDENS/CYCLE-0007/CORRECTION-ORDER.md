# CYCLE-0007 — CORRECTION ORDER
Parent audit: OUTBOX_CHATGPT/ORDENS/CYCLE-0006/AUDIT-RESULT.md
Status: CYCLE-0006 partial improvement accepted; fitting remains HOLD.

1. Work only in a disposable copy from original v72; preserve original SHA-256 and production meshes.
2. Resolve the 3 same-part negative samples in sweater arm-lowered pose (min -0.825 mm), using localized topology/weight correction. Preserve the current improvements elsewhere.
3. Resolve stretch edge sweater 700-701 (2.346x) and pants 318-319 (2.016x) without global smoothing or clearance inflation.
4. Diagnose Solidify miter spikes and 188 deep shell BVH pairs, especially shoulder/upper-arm and elbow folds. Test local crease/clamp/normal/offset strategy and verify actual evaluated shell geometry. Do not just relabel them.
5. Keep 3.5 mm exact Solidify and offset 0; expose precise live values.
6. Provide matched before/after renders plus clear, non-moiré wireframe close-ups: shoulder/cava, axilla, elbow, gusset, knee. Include full-body six poses.
7. Re-run two deterministic metrics runs and tests; report per-pose clearance distribution, same/cross-part negatives, stretch outliers, base and solidified BVH counts and shell classification.
8. Open exact named CYCLE0007 scene in live Mixar, verify object hashes and original unchanged.
9. Fitting approval remains separate: no unintended same-part negatives, bounded stretch, and resolved or rigorously explained shell intersections. No production promotion until every gate passes.
