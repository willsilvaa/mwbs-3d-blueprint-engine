# Reprodução CYCLE-0002
1. Copiar `homem-human-v72-blueprint-fit.blend` para `..._CYCLE0002_TESTCOPY.blend` (original intacto).
2. Mixar headless: `mixar -b --python source/audit/cycle0002_audit.py -- run1` (idem run2),
   com `source/scanner/` e `source/garment-forge-validation/` ao lado do script.
3. `python3 tests/test_metric_definitions.py metrics/cycle0002-metrics-run1.json metrics/cycle0002-metrics-run2.json`
   → METRIC_DEFINITION_TESTS_OK + REPRODUCIBLE_OK (mesmo arquivo/pose; só run_id/renders diferem).
Pose: distância em geometria de repouso (coords locais, definição v72); renders em pose neutra
(braços -22/+22°, cotovelos 8°, action desligada só na cópia).
