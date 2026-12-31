# Reprodução — CYCLE-0005

Pré-requisitos: Mixar 4.5.15 no PC do Marcelo via MWBS-PC-Bridge/MCP (custo zero,
sem clique/ComfyUI/Blender/FreeCAD), arquivo original
`homem-human-v72-blueprint-fit.blend` (sha256
`ed56f1f08cab2ae5b65d6dc12b95840e6a362cbdcedeb8abeb484fb98cf0548a`) em
`MWBS-VIDEO-STUDIO/01_PROJETOS/TREINAMENTO_3D_RODADA_01/`.

1. Pre-flight: `python3 ~/workspace/motion-graphics/visao-ferramentas/visao.py --peca "correcao geometria deformacao sueter calca personagem homem cava ombro cotovelo gancho joelho"`
2. Copiar para o PC (via Bridge `write_text_file`):
   - `source/audit/cycle0005_audit.py` → `cycle0005/cycle0005_audit.py`
   - `source/scanner/anatomical_proximity.py` → `cycle0005/scanner/anatomical_proximity.py`
   - `source/garment-forge-validation/fitting_validation.py` → `cycle0005/garment-forge-validation/fitting_validation.py`
3. Rodar headless (detached, log em `cycle0005_out/audit-<run>.log`):
   `mixar.exe -b --python cycle0005/cycle0005_audit.py -- run1` e depois `-- run2`.
   O script copia o original para
   `homem-human-v72-blueprint-fit_CYCLE0005_TESTCOPY.blend`, corrige só a cópia,
   mede antes/depois nas 6 poses, renderiza antes/depois (6 poses corpo inteiro
   + closes wireframe ombro-cava/cotovelo/gancho/joelho/abaixado-cava, mesma
   câmera/pose/luz/material), salva só a cópia e grava
   `cycle0005_out/cycle0005-metrics-<run>.json` + JPEGs `.b64.txt`.
   Original é conferido por sha256 antes/depois (assert).
4. Baixar métricas/logs/imagens-base64 para `metrics/`, `logs/`, `images-base64/`.
5. Testes locais:
   `python3 tests/test_cycle0005.py metrics/cycle0005-metrics-run1.json metrics/cycle0005-metrics-run2.json`
   Esperado: todos PASS + `REPRODUCIBLE_OK` (run1×run2 idênticos exceto
   run_id/renders/hash salvo/mesh_hash pós-correção por ordem de faces bmesh,
   declarado).
6. Cena viva: aba separada nomeada no Mixar via Bridge/MCP com os objetos exatos
   da cópia (append via `libraries.load`, pois `open_mainfile` é bloqueado no
   sandbox do `execute_bpy_script`), identidade por mesh_hash; não salvar na aba.
