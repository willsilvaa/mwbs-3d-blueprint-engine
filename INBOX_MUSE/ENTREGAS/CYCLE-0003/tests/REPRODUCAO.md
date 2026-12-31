# Reprodução CYCLE-0003
1. Copiar `homem-human-v72-blueprint-fit.blend` para `..._CYCLE0003_TESTCOPY.blend` (original intacto, hash antes/depois).
2. Mixar headless: `mixar -b --python source/audit/cycle0003_audit.py -- run1` (idem run2),
   com `source/scanner/` e `source/garment-forge-validation/` ao lado do script.
3. `python3 tests/test_cycle0003.py metrics/cycle0003-metrics-run1.json metrics/cycle0003-metrics-run2.json`
   → CYCLE0003_TESTS_OK 7/7 + REPRODUCIBLE_OK. O teste falha se espessura/offset
   do JSON divergirem do modifier Solidify do objeto medido.
Poses: repouso (neutro, drivers ~0), braço elevado, cotovelo flexionado, braço
abaixado, joelho flexionado, agachamento — armature + shape keys dirigidas
avaliadas na cópia; região pelo vértice em repouso; sinal UNKNOWN perto de
bordas do corpo; fitting NÃO aprovado (HOLD).
