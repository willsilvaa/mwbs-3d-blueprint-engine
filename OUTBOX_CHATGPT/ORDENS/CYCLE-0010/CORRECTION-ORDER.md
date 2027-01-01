# CYCLE-0010 — CORRECTION ORDER
## Adaptive skin-film clearance adapter and topology-first axilla/armhole reconstruction

**Issued:** 2027-01-01 (-03)  
**Previous cycle:** CYCLE-0009 (delivery reports Gate A PASS inherited, Gate B HOLD, Gate C HOLD, Gate D PASS).  
**Execution mode:** evidence-first, disposable copies only, non-destructive.  
**Priority:** resolve the two remaining geometric blockers.  
**Production status:** NOT AUTHORIZED.

---

## 0. Mission

Continue directly from the measured CYCLE-0009 results. Do not restart earlier cycles or repeat completed work.

CYCLE-0009 established:
- Gate B: uniform normal offsets 0 / 0.5 / 1 / 2 / 3 mm failed across five poses. Best worst-p1 was still -0.922 mm at 1 mm; the 2 and 3 mm offsets worsened due to concave axilla normal folding/crossing. The protected guide remains prohibited for projection.
- Gate C: baseline reproduced; C9A ease/masking candidate and C9B underarm transition/weight candidate both rejected. Baseline restored. A genuine topology/pattern rebuild with explicit seam correspondence remains the next action.
- Gate D: tools-only transfer receipt PASS with 3,002 copied files / 13,296,489 bytes and 3,002/3,002 SHA-256 matches. Do not repeat or expand that transfer. The mirror is not standalone because 88 identical files were already present in CYCLE-0001 staging.

C10 shall focus on:
1. A region-aware, collision-constrained skin-film adapter candidate, not another uniform offset sweep.
2. A topology-first local reconstruction of the sweater armhole, sleeve cap and underarm/cava transition, with explicit seam correspondence.
3. A clear integration-readiness report for the reusable tools, without building a parallel addon or claiming a production pipeline.

Do not make a pilot garment. Do not use the guide for Smart Cut projection unless Gate B passes. Do not promote any output.

## 1. Immutable baseline and provenance

Use the verified CYCLE-0009 disposable output as the experimental reference, after checking its recorded SHA-256 and identity. Create fresh C10 disposable copies. Never modify:
- canonical body `m_la01`;
- `BODY_WIREFRAME_GUIDE`;
- `m_la01_skeleton`;
- source sweater or pants;
- CYCLE-0007, CYCLE-0008 or CYCLE-0009 artifacts;
- canonical Brain or Unity project data.

Record exact source paths, hashes, object identities, transforms, units, frame, evaluated modifier stack, rig/pose, Blender/Mixar versions, commands, run IDs and exit codes. If the C9 saved file cannot be located or its hash does not match, stop and report HOLD; do not substitute an unverified scene.

No hidden assumption of vertex identity. A nearest-surface mapping must be explicitly identified as such.

## 2. Gate B — adaptive skin-film clearance adapter

### B1. Diagnose the failure mechanism before implementing
Use C9 measurements and identify, by region and pose:
- locations where normals fold, cross, flip or become unstable;
- concave axilla/underarm zones and boundary-adjacent UNKNOWN zones;
- whether penetration is caused by guide topology, pose deformation, correspondence error, normal direction or local curvature;
- whether the 6,216 boundary edges and other guide topology characteristics affect confidence.

Reproduce at least the C9 baseline and 1 mm candidate measurements on a fresh disposable copy before changing the method. Preserve the C9 raw metrics.

### B2. Build a local adaptive adapter candidate
Implement a small, isolated, reusable algorithm/module (or a clearly documented prototype if the existing tool API prevents implementation) that:
- computes body-to-guide closest-surface correspondence with BVH or equivalent;
- keeps signed and unsigned distances separate and marks unreliable normals/boundaries UNKNOWN;
- derives local clearance from measured signed distance, curvature/region and pose stability, not a global scale;
- constrains local displacement so adjacent samples do not create folds, crossed offsets, self-intersections or abrupt discontinuities;
- supports a smooth transition between regions while retaining the guide's topology and protected source;
- exposes parameters and deterministic diagnostics; no opaque auto-tuning;
- never silently converts UNKNOWN to PASS.

A local correction may move only a disposable adapter surface. It must not deform, overwrite or replace the protected canonical guide. Do not use blanket scaling or generic shrinkwrap as the solution. Do not use the adapter for garment projection during this cycle.

If a robust adaptive field cannot be implemented safely, deliver a measured failure analysis and a minimal algorithm specification instead of a fragile implementation.

### B3. Validation matrix and acceptance
Test neutral/T, rest, arms lowered, arms raised and elbow flexed. Add torso inclination if supported. Sample the same regions and retain consistent sample definitions across runs.

Report per pose and region: sample count; min, p1, p5, median, p95, max; negative count/depth; UNKNOWN count; signed/unsigned distance; normal flips; fold/crossing count; self-intersections; disconnected components; local displacement and confidence.

Predeclare tolerances before candidate runs. At minimum:
- worst p1 >= 0 mm in every required pose/region;
- negative samples <= 1% overall and no concentrated anatomical-region penetration;
- median clearance <= 3.5 mm;
- no new folds, crossed offsets, self-intersections or disconnected components;
- no worsening of topology or local deviation beyond declared tolerance.

A candidate is PASS only if all criteria pass and the visual evidence agrees. If not, Gate B remains HOLD. Do not pick a candidate based on one pose, one percentile or visual appearance alone.

### B4. Visual evidence
Provide full-mesh, legible evidence: body-only, guide-only, adapter-only and body+adapter overlays; front, side, back orthographic views; close-ups of both axillae; consistent camera/light/material; readable mm heatmap legend and zero reference. Include pose, object, run ID and candidate ID. Do not use point-only plots as the sole evidence. Preserve raw render outputs and disclose any render workaround or failure.

## 3. Gate C — topology-first armhole, sleeve-cap and underarm reconstruction

### C1. Reproduce and inspect baseline
Reproduce C9 baseline metrics from a fresh disposable copy, including the 8 pose suite. Identify exact faces/edges/vertices and seam loops involved in:
- armhole/cava;
- sleeve cap;
- underarm transition;
- side seam;
- visible shoulder flap/crease.

Separate garment-body collision, same-part collision, shell-thickness BVH collision, garment self-intersection and edge stretch. State whether each measurement is on base or evaluated mesh.

### C2. Construct topology/pattern candidates
Do not repeat C9A masking/ease-only or C9B generic weight/relax strategy. Create a true local pattern/topology reconstruction:
- define armhole and sleeve-cap seam loops explicitly;
- establish deterministic one-to-one or documented resampled seam correspondence, with orientation and notch order;
- compute and report seam lengths, ease distribution and mismatch before stitching;
- construct the underarm/side-seam transition from panel boundaries and controlled ease;
- preserve fabric thickness/profile and avoid anatomical sculpting into the garment;
- maintain manifold, connected topology and valid face orientation;
- isolate each candidate on a disposable garment duplicate.

Create at least two candidates only if their panel/topology/seam construction is meaningfully different. Otherwise build one candidate properly and explain why a second would be redundant. Preserve all rejected candidates and metrics.

Do not claim a complete 3D-to-2D flattening solver, nesting solver or production Smart Cut workflow unless separately implemented and proven. The C8 mathematical tests remain only mathematical-contract evidence; `develop_panel()` remains NOT IMPLEMENTED unless new source and tests demonstrate otherwise.

### C3. Validate and reject regressions
Test neutral/T, rest, arms lowered, arms raised, elbow flex, torso inclination, knee flex and squat for sweater and pants. If a pose cannot be generated, mark NOT RUN and explain; do not silently omit it.

Report:
- signed garment-body clearance, negative sample count and worst locations;
- garment self-intersections;
- shell BVH pairs, deep/rim collision classes and same-part pairs separately;
- edge stretch distribution, maximum and exact edge IDs;
- seam loop lengths, orientation, notch order and ease;
- connected components, boundary/non-manifold edges, loose vertices, duplicate edges, degenerate/inverted faces;
- before/after front, side, back and both axilla close-ups under identical camera/light.

Use the C9 declared tolerances as the minimum regression guard. A candidate fails if one metric improves while another protected metric regresses beyond tolerance. No PASS with unexplained negative clearance, self-intersections, stretch outliers or topology defects. If no candidate passes, restore the baseline in the disposable test scene and report HOLD with the smallest next correction.

## 4. Gate D — reusable-tool integration readiness (audit/specification only)

Gate D transfer is PASS from C9. Do not copy files, re-run transfer, create a second mirror, or expand the allowlist.

Audit only the reusable tooling required for the next stage:
- scanner / anatomical proximity outputs;
- wireframe guide identity and correspondence;
- adaptive clearance adapter;
- Smart Cut mathematical contracts and explicitly missing solver functions;
- Garment Forge panel, seam and mesh construction operators;
- test runner and evidence/manifest workflow;
- Mixar/Blender MCP connectivity and active session identity.

For each item label exactly one current maturity state as applicable: INSTALLED, ENABLED, SMOKE-TESTED, INTEGRATED, PRODUCTION-READY, HOLD, or NOT PRESENT. Do not infer integration from co-location, registration from source presence, or production readiness from a successful import.

Deliver a concise dependency graph and interface contract for a future Scanner → Surface Adapter → Pattern/Seam Construction → Garment Forge validation flow. This is a design/readiness artifact only. Do not implement a parallel addon, broad orchestrator, production pipeline or Unity integration in C10. Identify missing interfaces and the minimum next integration test.

## 5. Required deliverables

Publish immutable artifacts under:
`INBOX_MUSE/ENTREGAS/CYCLE-0010/`

Required:
- `DELIVERY.md`: exact status and evidence links for each gate; current order commit reference.
- `MANIFEST.json`: SHA-256, bytes, relative path, provenance for every artifact.
- `docs/ADAPTIVE-SKIN-FILM-ADAPTER.md`
- `docs/AXILLA-TOPOLOGY-REBUILD.md`
- `docs/ECOSYSTEM-INTEGRATION-READINESS.md`
- `source/`: only new/changed reusable source; no project dump or duplicate addon.
- `tests/`: deterministic tests, negative cases and regression tests.
- `metrics/`: raw baseline and candidate outputs for all runs.
- `images/`: full-resolution visual evidence plus image manifest.
- `logs/`: raw stdout/stderr, environment, preflight, commands, run IDs and exit codes.

Each gate must distinguish PASS, FAIL, HOLD, NOT RUN and NOT APPLICABLE. A generated file is not proof that a gate passed.

## 6. Prohibited actions

- No edits to canonical body, guide, rig, source garments or production scene.
- No global save, production promotion, garment pilot, Smart Cut projection or Unity export.
- No repeat of the 13 MB transfer and no additional payload copy.
- No copying full Brain/Unity projects or project assets.
- No broad masking, global scaling or generic weight smoothing as the primary geometric correction.
- No parallel addon or production orchestrator.
- No changes to prior cycle artifacts.
- No claim of visual validation from an unbound Mixar scene or unreadable evidence.
- No use of the protected guide for projection until Gate B PASS; no pilot garment until Gates B and C both PASS.

## 7. Final acceptance

| Gate | C10 requirement |
|---|---|
| A — Smart Cut math | Inherited C8 PASS only; no scope expansion |
| B — Adaptive skin-film adapter | PASS only if all predeclared clearance/topology/pose/visual criteria pass; otherwise HOLD |
| C — Axilla/armhole topology | PASS only if all required poses and metric classes pass without regression; otherwise HOLD |
| D — Integration readiness | Audit/specification delivered; transfer remains C9 PASS and is not repeated |
| Production / pilot / export | NOT AUTHORIZED |

C10 is complete when its evidence is reproducible and all statuses are explicit, even if B or C remains HOLD. Do not advance by schedule or optimism. Report the smallest next action for each HOLD gate.
