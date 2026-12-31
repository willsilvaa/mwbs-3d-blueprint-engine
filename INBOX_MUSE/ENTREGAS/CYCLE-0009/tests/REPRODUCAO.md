# Reproducao CYCLE-0009
Pre: Mixar 4.5.15 PC via Bridge/MCP custo zero; copia CYCLE-0008 sha256 e01131283360f3aa48bdbc76ba2691d02eeba76f34f6fd29daf3376aef55addc.
1. mixar -b --python cycle0009/cycle0009_audit.py -- run1 (e run2): copia fresca CYCLE0009, Gate B sweep, baseline 8 poses, C9A/C9B, restaura baseline, salva so a copia.
2. Renders processo separado: render9.py -- antes|depois|guia|guia2 (sem save).
3. Gate D: python3 source/audit/gate_d_receipt.py (sem recopiar).
4. Testes: python3 tests/test_cycle0009.py metrics/cycle0009-metrics-run1.json metrics/cycle0009-metrics-run2.json metrics/gate-d-receipt.json
Cena viva: abrir homem-human-v72-blueprint-fit_CYCLE0009_TESTCOPY.blend no Mixar do PC; nao salvar sobre original/CYCLE-0007/CYCLE-0008.
