# Reprodução CYCLE-0004
1. Copiar `homem-human-v72-blueprint-fit.blend` para
   `homem-human-v72-blueprint-fit_CYCLE0004_TESTCOPY.blend` (o script faz
   a cópia; original intacto, sha256 antes/depois assertado).
2. Mixar headless (custo zero, sem clique):
   `mixar -b --python source/audit/cycle0004_audit.py -- run1` (idem run2),
   com `source/scanner/` e `source/garment-forge-validation/` ao lado do
   script (layout `cycle0004/` no PC). O script mede ANTES, corrige só a
   cópia (shape keys de trigger errado zeradas, corretivas espelhadas/
   suavizadas e por pose, pesos cava/gancho, topologia local
   pentágono→quad+tri, normais/winding), mede DEPOIS, renderiza
   antes/depois e salva só a cópia.
3. `python3 tests/test_cycle0004.py metrics/cycle0004-metrics-run1.json metrics/cycle0004-metrics-run2.json`
   → CYCLE0004_TESTS_OK + REPRODUCIBLE_OK (run1×run2 idênticos exceto
   run_id/renders/hash do arquivo salvo).
4. Abrir a cópia exata salva como aba/cena separada no Mixar desktop
   conectado (mixar_scene_new + open_mainfile da cópia nessa aba),
   registrar cena/sessão/hash/objetos e screenshots da cena viva em
   `logs/live-scene-verification.json`; não salvar na aba (hash confere).
Fitting NÃO aprovado se restarem interseções (HOLD separado da entrega).
