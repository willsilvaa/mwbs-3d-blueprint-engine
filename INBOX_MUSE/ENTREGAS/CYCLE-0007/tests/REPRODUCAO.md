# Reprodução — CYCLE-0007

Pré-requisitos: Mixar no PC do Marcelo via MWBS-PC-Bridge/MCP (custo zero,
sem clique/ComfyUI/Blender/FreeCAD), original
`homem-human-v72-blueprint-fit.blend` sha256
`ed56f1f08cab2ae5b65d6dc12b95840e6a362cbdcedeb8abeb484fb98cf0548a`.
Ordem: `OUTBOX_CHATGPT/ORDENS/CYCLE-0007/CORRECTION-ORDER.md`
(47c6e3a + c5c595b + 63c7c3c + 334106e); auditoria CYCLE-0006 `6db1aed`.

1. Pre-flight `visao.py --peca "roupa personagem sueter calca skin-film Smart Cut CYCLE-0007"`.
2. Copiar via Bridge: `source/audit/cycle0007_audit.py` → `cycle0007/`,
   scanner e fitting_validation idem (diff vazio vs CYCLE-0006).
3. Headless: `mixar.exe -b --python cycle0007/cycle0007_audit.py -- run1`
   e `-- run2`. O script copia o original para
   `..._CYCLE0007_TESTCOPY.blend`, inventaria o filme
   `BODY_WIREFRAME_GUIDE` somente leitura, reproduz CYCLE-0005 + CYCLE-0006
   (ANTES auditado), tenta A7/C7 com guarda de score, testa variantes
   Solidify na casca avaliada, mede/renderiza antes/depois (6 poses +
   closes wireframe limpos 960×720, fio 0,7 mm), salva só a cópia.
4. Testes: `python3 tests/test_cycle0007.py metrics/...run1.json metrics/...run2.json`
   → 33/33 + REPRODUCIBLE_OK; `python3 tests/test_smart_cut_pattern_math.py`
   → 13/13.
5. Cena viva `CYCLE0007_TESTCOPY_v72` via append `libraries.load`
   (open_mainfile bloqueado no sandbox), mesh_hash idêntico ao run2,
   Solidify exato via bpy; não salvar na aba.
