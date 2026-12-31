# Reprodução — CYCLE-0006

Pré-requisitos: Mixar 4.5.15 no PC do Marcelo via MWBS-PC-Bridge/MCP (custo zero,
sem clique/ComfyUI/Blender/FreeCAD), arquivo original
`homem-human-v72-blueprint-fit.blend` (sha256
`ed56f1f08cab2ae5b65d6dc12b95840e6a362cbdcedeb8abeb484fb98cf0548a`) em
`MWBS-VIDEO-STUDIO/01_PROJETOS/TREINAMENTO_3D_RODADA_01/`.
Ordem: `OUTBOX_CHATGPT/ORDENS/CYCLE-0006/CORRECTION-ORDER.md` commit `d685c95`;
auditoria CYCLE-0005 `8262da8`.

1. Pre-flight: `python3 ~/workspace/motion-graphics/visao-ferramentas/visao.py --peca "CYCLE-0006 correcao localizada sueter axila calca gancho joelho shell"`
2. Copiar para o PC (via Bridge `write_text_file`):
   - `source/audit/cycle0006_audit.py` → `cycle0006/cycle0006_audit.py`
   - `source/scanner/anatomical_proximity.py` → `cycle0006/scanner/anatomical_proximity.py`
   - `source/garment-forge-validation/fitting_validation.py` → `cycle0006/garment-forge-validation/fitting_validation.py`
3. Rodar headless (detached, log em `cycle0006_out/audit-<run>.log`):
   `mixar.exe -b --python cycle0006/cycle0006_audit.py -- run1` e depois `-- run2`.
   O script copia o original para
   `homem-human-v72-blueprint-fit_CYCLE0006_TESTCOPY.blend`, reproduz as
   correções do CYCLE-0005 na cópia (baseline = estado defeituoso auditado,
   medido/renderizado como ANTES), aplica as correções localizadas do
   CYCLE-0006 (correção mascarada incremental de shape keys só nos vértices
   medidos defeituosos + anel de vizinhos, passes A–A4 aceitos por score,
   A5 revertido; solver global/pesos fortes medidos piores e rejeitados,
   declarado no JSON), mede DEPOIS nas 6 poses
   (min/p5/mediana/p95/max, negativos mesma/cross-part individuais, stretch
   outliers, BVH base/solidificado + classificação da casca por
   região/pose/parte/profundidade), renderiza antes/depois (6 poses corpo
   inteiro + closes wireframe ombro-cava/cotovelo/gancho/joelho/abaixado-cava/
   axila, mesma câmera/pose/luz/material), salva só a cópia e grava
   `cycle0006_out/cycle0006-metrics-<run>.json` + JPEGs `.b64.txt`.
   Original é conferido por sha256 antes/depois (assert). Solidify é
   reportado em alta precisão (`thickness_m_repr` = `0.0035`; o
   arredondamento genérico para `0.004` é declarado, não usado).
4. Baixar métricas/logs/imagens-base64 para `metrics/`, `logs/`, `images-base64/`.
5. Testes locais:
   `python3 tests/test_cycle0006.py metrics/cycle0006-metrics-run1.json metrics/cycle0006-metrics-run2.json`
   Esperado: todos PASS + `REPRODUCIBLE_OK` (run1×run2 idênticos exceto
   run_id/renders/hash salvo/mesh_hash pós-correção por ordem de faces bmesh,
   declarado).
6. Cena viva: aba separada nomeada `CYCLE0006_TESTCOPY_v72` no Mixar via
   Bridge/MCP com os objetos exatos da cópia (append via `libraries.load`,
   pois `open_mainfile` é bloqueado no sandbox do `execute_bpy_script`),
   identidade por mesh_hash + Solidify exato via bpy; não salvar na aba.
