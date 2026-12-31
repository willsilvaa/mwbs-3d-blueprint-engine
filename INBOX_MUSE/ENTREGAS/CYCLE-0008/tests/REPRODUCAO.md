# Reprodução — CYCLE-0008

Pré-requisitos: Mixar 4.5.15 no PC do Marcelo via MWBS-PC-Bridge/MCP (custo
zero, sem clique/ComfyUI/Blender/FreeCAD), original
`homem-human-v72-blueprint-fit.blend` sha256 `ed56f1f0…`, cópia CYCLE-0007
salva sha256 `06cd4977…`. Ordem: `OUTBOX_CHATGPT/ORDENS/CYCLE-0008/CORRECTION-ORDER.md`
head `ea7b0699…`.

1. Pre-flight `visao.py --peca "CYCLE-0008 blueprint gates"` (log em `logs/`).
2. Gate A: `python3 tests/test_smart_cut_pattern_math.py` → 36/36, duas vezes
   em workspaces limpos, saídas idênticas.
3. Gates B/C: copiar via Bridge `source/audit/cycle0008_audit.py` →
   `cycle0008/`, scanner e fitting_validation idem (diff vazio vs CYCLE-0007).
   Headless: `mixar.exe -b --python cycle0008/cycle0008_audit.py -- run1` e
   `-- run2`. O script copia a cópia CYCLE-0007 para
   `..._CYCLE0008_TESTCOPY.blend`, mede Gate B (identidade + distâncias
   regionais + skinning analítico amostrado), baseline 8 poses, candidatos
   C8A/C8B com tolerâncias predeclaradas, restaura baseline se rejeitados,
   renderiza antes/depois + closes + scatter do guia, salva só a cópia.
4. Testes: `python3 tests/test_cycle0008.py metrics/...run1.json metrics/...run2.json`
   → 18/18 + REPRODUCIBLE_OK.
5. Cena viva para auditoria direta: abrir no Mixar do PC o arquivo
   `homem-human-v72-blueprint-fit_CYCLE0008_TESTCOPY.blend` (cena
   `CAND_human-la`, objetos `m_la01`, `BODY_WIREFRAME_GUIDE`,
   `GF_homem_roupa_sueter`, `GF_homem_roupa_calca`, rig `m_la01_skeleton`).
   Não salvar por cima do original/cópia CYCLE-0007.
