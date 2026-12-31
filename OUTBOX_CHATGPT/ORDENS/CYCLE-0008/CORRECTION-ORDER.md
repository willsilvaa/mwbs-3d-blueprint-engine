# CYCLE-0008 — CORRECTION ORDER
## Smart Cut hardening, skin-film correspondence, fitting remediation and workstation mirror decision

**Issued:** 2026-12-31 (-03)  
**Previous delivery:** CYCLE-0007, commit `488e7bc8406d8b8687f78c3a7d3b9132df961209`  
**Previous status:** delivery READY_FOR_AUDIT; fitting HOLD; skin-film/Smart Cut pilot HOLD; Brain/Unity mirror HOLD.  
**Execution mode:** staged, evidence-first, non-destructive. No production promotion, no global save, no original-scene overwrite, no Unity export.

---

## 0. Mission and non-negotiable constraints

CYCLE-0008 is a corrective engineering cycle, not a rebuild. Preserve all CYCLE-0007 source, tests, metrics, images, receipts and the original project. Do not delete, rename, overwrite or silently replace any prior artifact.

The objective is to close four independently gated issues:
1. Correct and strengthen Smart Cut mathematical contracts and tests.
2. Establish whether the protected skin-film guide can be mapped to the actual body surface in a common coordinate frame and pose.
3. Remediate the known garment fitting defects without trading one failure for another.
4. Resolve the Brain/Unity mirror discrepancy with an explicit owner decision and verifiable two-way inventory.

**No pilot T-shirt construction is authorized in this cycle until Gates A, B and C pass.** No edit to the protected body, skin film, rig, existing sweater or pants is authorized. Work only in disposable copies and isolated source/test branches.

## 1. Required preflight and provenance

Before editing:
- Read the complete CYCLE-0007 order, delivery, manifest, source, tests, run1/run2 metrics, live verification, image manifest and mirror inventory.
- Read canonical Brain read-first instructions, procedural tooling inventory, V2 orchestrator/combination plan and operation gate. Record each preflight result; a planned capability combination is not an executed PASS.
- Confirm exact active Mixar scene/session, exact object names, data-block names, transforms, parent/armature bindings, modifiers, coordinate assumptions, units and pose for every measurement.
- Record Git commit, branch, dirty state and SHA-256 for all inputs and outputs.
- Keep the original file hash and CYCLE-0007 disposable test-copy hash as immutable baselines. Create a new CYCLE-0008 disposable copy; never reuse a prior test copy as the only rollback.
- All numerical reports must include units, coordinate frame, sample count, algorithm/version, pose, evaluated-vs-base mesh status and confidence/unknown classification.

## 2. Gate A — Smart Cut mathematical correctness

Target source: `INBOX_MUSE/ENTREGAS/CYCLE-0007/source/smart-cut/smart_cut_pattern_math.py` and its tests. Extend the existing module; do not create a competing Smart Cut implementation.

### A1. Seam orientation is a hard validation gate
- Fix `seam_pair_report()` so orientation compatibility is part of the actual status decision, not merely a diagnostic field.
- Define the convention explicitly: paired seam boundaries must traverse in opposite directions when assembled, after accounting for endpoint correspondence and any intentional panel orientation transform.
- Return distinct machine-readable statuses, e.g. `PASS`, `FAIL_LENGTH_MISMATCH`, `FAIL_ORIENTATION`, `FAIL_NOTCH_ORDER`, `HOLD_AMBIGUOUS_MAPPING`.
- Do not reverse input arrays silently. If a safe reversal is proposed, return an explicit suggested mapping and require caller acceptance.
- Add regression tests for identical orientation, opposite orientation, reversed start index, unequal point counts, cyclic offset, duplicated points, degenerate loops and ambiguous matching.

### A2. Distortion report must measure angular distortion
- Add a documented angular/shape distortion metric for 3D panel to 2D pattern development. State the mathematical definition and units (degrees or dimensionless).
- Report at minimum edge-length strain, area change, angular deviation and local worst-case values, with robust percentiles and invalid/degenerate triangle counts.
- Ensure triangulation is stable and deterministic; do not compare unrelated triangulations as if they were corresponding material elements.
- Add tests using analytically known planar, isometric, stretched, sheared and degenerate examples.
- Do not claim a complete flattening solver if the module only evaluates an already flattened panel. Clearly separate `flatten/develop` from `distortion_evaluate`.

### A3. Cut/seam geometry contracts
- Preserve separate stitch line and cut line.
- Validate seam allowance offset direction, corner joins, self-intersection, narrow-feature collapse and closed-loop orientation.
- Validate notch placement, paired notch count/order and distance-to-corner limits.
- Validate grainline direction against allowed fabric rotation; reject forbidden rotations rather than silently allowing them.
- Add deterministic nesting tests for rotated rectangles, concave patterns, holes, grain-restricted pieces, multiple fabric widths and collision/spacing margins. State clearly that a shelf/bounding-box packer is a baseline heuristic, not an industrial global optimum.
- All tolerances must be explicit configuration values, not magic constants.

### A4. Test evidence
- Run unit tests with the project-supported Python version.
- Include negative tests proving invalid geometry is rejected.
- Run the suite twice from clean temporary workspaces and compare deterministic outputs.
- Publish exact commands, environment, stdout/stderr, test counts and exit codes. A claimed PASS without raw reproducible output is not accepted.

**Gate A PASS:** every defect above has a regression test; all tests pass twice; mathematical limitations are documented. Otherwise HOLD.

## 3. Gate B — protected skin-film/body correspondence

Known CYCLE-0007 facts:
- Guide: `BODY_WIREFRAME_GUIDE` (CYCLE-0007 live copy used suffix `.004`); declared status `GUIDE_ONLY_NOT_ANATOMICAL_SCAN`; 276,437 vertices, 549,476 edges, 273,184 faces; T-pose/arms-open bounds approximately 1.585 × 0.316 × 1.830 m; Z-up assumption; hidden from selection/render.
- CYCLE-0007 sampled 3,005 guide vertices against the then-current body and reported signed-distance median +70.2 mm, p5 −4.7 mm, p95 +269.5 mm. This is a HOLD, not proof of a uniform clothing offset.
- CYCLE-0007 delivery refers to body `m_la01.005` and guide `BODY_WIREFRAME_GUIDE.004`; earlier context used `m_la01.004` and `BODY_WIREFRAME_GUIDE.003`. Never mix suffixes or sessions.

### B1. Re-establish identity and coordinate frame
- Determine whether guide and body share the same source mesh, armature, bind pose, transforms, scale, origin, units and evaluated pose.
- Compare object/world/local matrices, parent chains, armature modifiers, vertex groups, shape keys and evaluated depsgraph geometry.
- Determine whether guide vertex positions are in bind pose, rest pose, current pose or an independently transformed pose.
- Record vertex correspondence only if an actual stable mapping exists. Do not infer correspondence from equal vertex counts, similar names or proximity alone.
- If pose mismatch is present, test a read-only mapping using the same armature/pose evaluation. Never edit the protected source objects.

### B2. Surface correspondence and clearance report
- Use evaluated body triangles and a robust closest-point/BVH method; classify ambiguous regions near open/non-manifold boundaries as UNKNOWN.
- Report signed and unsigned distance separately. Do not trust signed distance where body normals are inconsistent or the body is open/non-manifold.
- Report per anatomical region and per pose: min, p1, p5, median, p95, max, penetration count/depth, unmatched/unknown count and confidence.
- Include visual evidence: body only, guide only, overlay, signed-distance heatmap and orthographic front/side/back views. Images must identify scene, object names, pose and run ID.
- Compare the guide against the actual body surface, not the bounding box or centroid alone.
- Do not apply a blanket shrinkwrap, scale or offset to the protected guide. Any proposed transform must be tested on a disposable copy and justified by measured residuals.

### B3. Decision
- If guide-body correspondence is reliable and stable across neutral/T and representative movement poses, submit a proposed non-destructive adapter/projection method for review.
- If it is not reliable, retain HOLD and state whether the correct next action is re-generation from the canonical scanner, common-rig evaluation, or another explicit source-of-truth correction.
- Do not use the guide for Smart Cut projection or garment generation until this gate passes.

**Gate B PASS:** verified common coordinate/pose provenance, stable regional surface correspondence, interpretable signed clearance and visual evidence; otherwise HOLD.

## 4. Gate C — fitting remediation without regression

Use only the CYCLE-0007 disposable copy and a fresh CYCLE-0008 test copy. Preserve original sweater, pants, body and rig hashes.

Known CYCLE-0007 issues to reproduce before changing anything:
- Sweater, lowered-arm pose: same-part minimum clearance worsened from −0.825 mm to −1.027 mm in the selected A7 variant; negative sample count changed 3 to 5.
- Stretch maximum remained above 2× (approximately 2.330× on the cited edge).
- Pants had a cited edge stretch around 2.016× in the baseline report.
- Evaluated shell BVH reported 2,628 intersection pairs, with 10 classified deep in the CYCLE-0007 run2 summary. Reproduce with the same exact pair filters and report definitions before comparing.
- Body topology is open/non-manifold and has inconsistent normals; signed-distance trust must be reduced near boundaries. Do not "repair" the body as part of this cycle.

### C1. Reproduce and localize
- Re-run baseline metrics from immutable CYCLE-0007 artifacts.
- Identify exact object, shape key/pose, vertex/edge/face IDs, local coordinates, anatomical region and corresponding image for every worst case.
- Separate garment-body collision, garment self-intersection, shell-thickness intersection and adjacent-face BVH pairs. Do not aggregate unlike categories.
- Verify whether stretch is measured on base mesh, evaluated mesh or deformed shape-key geometry; state reference edge length and current edge length.

### C2. Controlled correction
- Propose at least two isolated correction candidates for the axilla/cava, sleeve/armhole and lowered-arm region.
- Preserve the user's no-anatomical-sculpting-in-fabric rule: no molded chest/arm anatomy. Shape comes from pattern ease, fabric properties, seams and drape.
- Do not use global garment scaling as a local fit fix.
- Do not modify body, film, rig, source garments or production shape keys. Work on disposable duplicates.
- Evaluate neutral/T, arms lowered, arms raised, elbow flex and at least one torso movement pose.
- Track fit, stretch, shell collision, seam integrity and topology together. A candidate is not an improvement if any protected metric regresses beyond its declared tolerance.

### C3. Acceptance
- Define tolerances before candidate evaluation.
- No unexplained negative garment-body clearance in intended wear regions.
- No non-adjacent garment self-intersections or shell collisions beyond explicitly accepted and documented numerical tolerance.
- No unintentional open boundaries, disconnected components, loose vertices, duplicate edges, degenerate/inverted faces or broken seam loops.
- Stretch outliers must be below the declared material-specific limit or explicitly marked HOLD with a physically justified fabric profile.
- Compare all metrics and visual views before/after; preserve rejected candidates and explain why they failed.

**Gate C PASS:** all required poses pass the predeclared fit/topology/collision thresholds without regression. Otherwise fitting remains HOLD.

## 5. Gate D — Brain and Unity workstation mirror resolution

CYCLE-0007 `docs/MIRROR-INVENTORY.md` reports that the Muse VM searched `~/workspace` and did not find local `BR_Brain` or the Unity project; it found only `agency-agents`. It also says the addon is installed/registered on the user's PC, not on that VM. The user reports that the Muse has copies on his PC. This may be a different machine or execution environment; do not assume either report is wrong.

### D0. Project payload is first-class data — not just tools

The reported ~9 GB must NOT be classified as "tools only". The Brain and Unity roots may contain complete creative/technical projects and their dependencies. The goal is to preserve the complete working environment, not merely copy Python scripts or addon folders.

Inventory and classify the full source tree before proposing exclusions:
- **Projects and workspaces:** every project root, Unity project, Blender/Mixar project, game prototype, application, experiment, branch/worktree and project-specific configuration.
- **3D production assets:** .blend files, scenes, meshes, rigs, animations, simulations, caches required to reopen a project, textures, materials, HDRIs, references, scans, exports and linked libraries.
- **Unity content:** Assets, Packages, ProjectSettings, .meta/GUID files, scenes, prefabs, models, textures, materials, animation controllers, scripts, addressable content and project-local packages.
- **Brain and tooling:** algorithms, addons, scripts, documentation, instructions, orchestration data, tests, fixtures, manifests and operational receipts.
- **External dependencies:** linked libraries, asset paths, symlinks, environment files (secrets redacted from reports), package registries and tool/plugin version requirements.

For each project, record its name, absolute root, type, last-modified evidence, size, file count, required dependencies, whether it opens, and whether any assets are stored outside the root. Build a dependency map so that a project is not copied without the libraries/assets it needs.

Do not exclude files merely because they are large or are not source code. Do not classify .blend, .unity, .fbx, .obj, .png, .exr, .wav, .mp4, simulation caches or reference assets as disposable by extension alone. A cache or generated asset may be excluded only after proving it is reproducible and not needed to reopen, inspect or continue a project.

The 9 GB figure is a preliminary estimate, not a target size or a copy authorization. First produce:
1. Full directory inventory and size breakdown by project/category.
2. List of complete projects discovered, including projects nested inside Brain or Unity roots.
3. Missing external dependencies and linked assets.
4. Proposed copy set, proposed exclusions with reasons, and estimated transfer size.
5. Backup and two-way SHA-256 manifest plan.

The user wants the Muse workstation to retain a usable complete copy of the projects as well as tools. If storage or transfer limits require prioritization, do not silently omit projects: report the constraint and ask for a decision. No transfer until the exact source/target machines and roots, backup, inventory and user approval are established.

### D1. Identify machines and roots
- State exactly which machine/VM/desktop is running the Muse agent for this task, with hostname, OS and execution environment (redact secrets and private tokens).
- Ask the user only if the machine identity or transfer route cannot be established safely.
- On the Muse execution machine, search all authorized mounted/workspace roots for the full `BR_Brain` and Unity project. Do not stop at an arbitrary depth-3 search if the actual root is known.
- Separately identify the user's PC roots through the authorized PC Bridge. Do not conflate the Muse VM with the Muse's PC.
- Report absolute roots, project versions, branches/remotes/commits, dirty/untracked status, addon source/install/registration locations.

### D2. Mirror policy
- Canonical Brain/Unity working copy remains the user's designated PC unless the user explicitly changes that decision. GitHub remains the shared order/delivery/audit channel, not a substitute for the full Unity project.
- If the Muse already has a complete local copy on a separate PC, verify it by manifests and synchronize only after confirming the exact machine and root.
- If the Muse is running in a VM without those copies, do not create a massive copy blindly. Propose transfer method, storage estimate, required folders and backup plan; obtain explicit user approval before copying.
- Preserve the complete Brain and Unity project: `Assets`, `Packages`, `ProjectSettings`, all relevant `.meta` files/GUIDs, scripts, addons, docs, test fixtures and project-specific configuration. Exclude only documented regenerable caches/build outputs.
- Never use destructive mirror flags. Never overwrite destination-only changes. Create dated backup and SHA-256 manifests before sync; compare source→destination and destination→source.
- After sync, verify file counts, missing/extra/conflicting paths, hashes, Unity version/package lock, Unity open and Console status where Unity is installed, and addon source/install registration.

**Gate D PASS:** machine identity and exact roots established; full manifests reconcile; no unresolved conflicts; Unity/addon integrity verified. If the user must approve transfer or choose which PC is canonical, HOLD and ask explicitly.

## 6. Required deliverable layout

Create a new immutable delivery folder:

`INBOX_MUSE/ENTREGAS/CYCLE-0008/`

Required files:
- `DELIVERY.md` — status per gate, exact commit(s), environment and limitations.
- `MANIFEST.json` — SHA-256, size, relative path and source provenance for every artifact.
- `docs/SMART-CUT-FIX-REPORT.md` — defect, correction, mathematical contract and limitation.
- `docs/SKIN-FILM-CORRESPONDENCE.md` — scene/object provenance, transforms, pose and regional metrics.
- `docs/FITTING-REMEDIATION.md` — reproducible baseline, candidate comparison and pose results.
- `docs/MIRROR-RESOLUTION.md` — machine identity, roots, manifests, sync result or exact HOLD reason.
- `source/` — only changed/new source files; do not copy unchanged project code unnecessarily.
- `tests/` — new regression tests and exact test commands/results.
- `metrics/` — raw JSON results for baseline and each candidate, with run IDs.
- `images/` — evidence images with a manifest and captions.
- `logs/` — raw stdout/stderr, environment and preflight receipts.

Every report must distinguish **PASS**, **FAIL**, **HOLD**, **NOT RUN** and **NOT APPLICABLE**. Do not label a section complete because files were created. Include all failing tests and rejected candidates.

## 7. Explicitly prohibited in CYCLE-0008

- No production promotion, no final garment approval, no global Mixar save, no overwriting original .blend, no protected body/film/rig edits.
- No garment pilot or Smart Cut projection before Gates A and B pass.
- No Unity export or runtime integration.
- No new parallel scanner, second Garment Forge addon, second extrusion engine or duplicate Smart Cut package.
- No unverified claims of visual inspection, test PASS, mirror completion or original preservation.
- No automatic synchronization or large transfer without machine/root verification, backup, manifest and required user approval.

## 8. Final acceptance summary

The delivery must conclude with this exact gate table:

| Gate | Required result |
|---|---|
| A — Smart Cut math | PASS / HOLD |
| B — Skin-film correspondence | PASS / HOLD |
| C — Garment fitting | PASS / HOLD |
| D — Brain/Unity mirror | PASS / HOLD |
| Production promotion | NOT AUTHORIZED |

**CYCLE-0008 is complete only when each gate has reproducible evidence.** If any gate remains HOLD, report the exact blocker and the smallest next action. Do not advance to T-shirt pilot by schedule or optimism.
