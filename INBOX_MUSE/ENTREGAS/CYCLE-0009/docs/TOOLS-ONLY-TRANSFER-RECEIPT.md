# Gate D — Recibo formal tools-only: PASS
{
 "operacao": "transferencia tools-only executada pos-ordem CYCLE-0009, registrada HEAD 92d3011090a7334efbf290b3680929ff288720ea; recibo formal neste ciclo, SEM recopiar",
 "origem": "PC Windows Marcelo, REA-GAME/TheForest_Unity6_MCP (canonico, intacto, somente leitura via Bridge)",
 "destino": "VM Linux Optimus, ~/workspace/brain-unity-mirror/TheForest_Unity6_MCP/",
 "metodo": "manifesto filtrado ferramentas/algoritmos; tar ferramentas-ausentes.tar.gz; SHA-256 arquivo a arquivo",
 "manifesto_filtrado": {
  "arquivos": 3090,
  "bytes": 13628121
 },
 "copiados": {
  "arquivos": 3002,
  "bytes": 13296489
 },
 "pulados_identicos": {
  "arquivos": 88,
  "nota": "77 GARMENT_FORGE_BLENDER + 11 BLUEPRINT_ENGINE, presentes em blueprint-cycle0001-staging; espelho sozinho NAO e standalone"
 },
 "reconciliacao": {
  "hash_ok": "3002/3002 (auditoria local recomputada)",
  "faltando": 0,
  "extras": 0,
  "divergentes": 0,
  "arquivos_vivos_alterados": [
   "BR_Brain/state_live.json",
   "BR_Brain/Team/live.json"
  ]
 },
 "denylist_violacoes": [],
 "assets_fora_shader": [],
 "tar_rollback": {
  "arquivo": "downloads/ferramentas-ausentes.tar.gz",
  "bytes": 3208325,
  "sha256": "0c052ab505eed351b76447b24b18206e562aeec7a231963159b8e239987e36dc",
  "membros": 3002,
  "bytes_membros": 13296489,
  "rollback": "apagar destino do espelho na VM (origem Windows nunca tocada); restaurar extraindo o tar; sem sync destrutivo, sem flags de delete"
 },
 "smoke_tests": [
  {
   "teste": "import anatomical_proximity",
   "exit": 0,
   "stdout": "IMPORT_OK anatomical_proximity",
   "stderr": ""
  },
  {
   "teste": "import smart_cut_pattern_math",
   "exit": 0,
   "stdout": "IMPORT_OK smart_cut_pattern_math",
   "stderr": ""
  },
  {
   "teste": "AST parse 356 .py do espelho (sem executar)",
   "exit": 0,
   "falhas": 0
  },
  {
   "teste": "Smart Cut 36 testes (cycle0008, script direto)",
   "exit": 0,
   "stdout": "ected\nPASS test_seam_duplicated_points_rejected\nPASS test_seam_ease_band_is_hold\nPASS test_seam_identical_orientation_fails_hard\nPASS test_seam_identical_orientation_input_not_mutated\nPASS test_seam_length_mismatch_distinct_status\nPASS test_seam_notch_order_pairing\nPASS test_seam_opposite_orientation_passes\nPASS test_seam_reversed_start_index_cyclic_offset\nPASS test_seam_self_intersecting_rejected\nPASS test_seam_unequal_point_counts_pass_by_length\nPASS test_triangulation_deterministic\n36/36 PASS"
  }
 ]
}
Categorias: {
 ".agents": {
  "arquivos": 2,
  "bytes": 13437
 },
 ".vscode": {
  "arquivos": 1,
  "bytes": 2016
 },
 "AGENTS.md": {
  "arquivos": 1,
  "bytes": 34117
 },
 "Assets": {
  "arquivos": 110,
  "bytes": 145496
 },
 "BR_Brain/00_PROCEDURAL_TOOLING_READ_FIRST.md": {
  "arquivos": 1,
  "bytes": 62307
 },
 "BR_Brain/00_SAVE_GATE_READ_FIRST.md": {
  "arquivos": 1,
  "bytes": 779
 },
 "BR_Brain/00_START_HERE.md": {
  "arquivos": 1,
  "bytes": 41642
 },
 "BR_Brain/ASSET_PROVENANCE.md": {
  "arquivos": 1,
  "bytes": 957
 },
 "BR_Brain/AUDITORIA_BASE_MILITAR_20261108.md": {
  "arquivos": 1,
  "bytes": 16399
 },
 "BR_Brain/AUDITS": {
  "arquivos": 640,
  "bytes": 1482586
 },
 "BR_Brain/AUTO_TOOLING": {
  "arquivos": 400,
  "bytes": 4795612
 },
 "BR_Brain/BACKUP_POLICY.md": {
  "arquivos": 1,
  "bytes": 659
 },
 "BR_Brain/BLUEPRINT_ENGINE": {
  "arquivos": 16,
  "bytes": 54825
 },
 "BR_Brain/CHARACTER_SCAN": {
  "arquivos": 7,
  "bytes": 40842
 },
 "BR_Brain/CURRENT_TASK.md": {
  "arquivos": 1,
  "bytes": 56979
 },
 "BR_Brain/DECISIONS.md": {
  "arquivos": 1,
  "bytes": 1700
 },
 "BR_Brain/EXTERNAL_SKILLS": {
  "arquivos": 280,
  "bytes": 395704
 },
 "BR_Brain/GARMENT_FORGE_BLENDER": {
  "arquivos": 226,
  "bytes": 1180916
 },
 "BR_Brain/INSTRUCOES_GPT_SECUNDARIO_20261108.md": {
  "arquivos": 1,
  "bytes": 1921
 },
 "BR_Brain/ISLAND_BUILDINGS_MASTER_MAP_20261114.md": {
  "arquivos": 1,
  "bytes": 13546
 },
 "BR_Brain/KARIN_TOWER": {
  "arquivos": 2,
  "bytes": 6350
 },
 "BR_Brain/MIXAR_3D_PIPELINE": {
  "arquivos": 374,
  "bytes": 1098302
 },
 "BR_Brain/MULTIVIEW_SDF": {
  "arquivos": 5,
  "bytes": 32853
 },
 "BR_Brain/MWBS_Blender_V1": {
  "arquivos": 22,
  "bytes": 72565
 },
 "BR_Brain/MWBS_Blender_V1_Addon": {
  "arquivos": 8,
  "bytes": 37293
 },
 "BR_Brain/MWBS_UNITY_SUPERVISOR_MASTER_MISSION_20261103.md": {
  "arquivos": 1,
  "bytes": 7844
 },
 "BR_Brain/NEXT_STEPS.md": {
  "arquivos": 1,
  "bytes": 997
 },
 "BR_Brain/OCEAN_PRECHECK_LATEST.txt": {
  "arquivos": 1,
  "bytes": 361
 },
 "BR_Brain/OWNER_DECISION_OFFICIAL_SUPERHERO_ROYALE_UI_20261123.md": {
  "arquivos": 1,
  "bytes": 2877
 },
 "BR_Brain/OWNER_DECISION_REJECT_V421_USE_ORIGINAL_MAP_20261122.md": {
  "arquivos": 1,
  "bytes": 2016
 },
 "BR_Brain/PERFORMANCE_BUDGET.md": {
  "arquivos": 1,
  "bytes": 893
 },
 "BR_Brain/PLAN.md": {
  "arquivos": 1,
  "bytes": 1199
 },
 "BR_Brain/PLANO_CABELO_CONTATO_ANATOMICO_V495.md": {
  "arquivos": 1,
  "bytes": 2379
 },
 "BR_Brain/PLANO_VIARIO_GPT_SECUNDARIO_20261108.md": {
  "arquivos": 1,
  "bytes": 5768
 },
 "BR_Brain/PROCEDURAL_TOOLING": {
  "arquivos": 383,
  "bytes": 2021887
 },
 "BR_Brain/PROTOCOL.md": {
  "arquivos": 1,
  "bytes": 818
 },
 "BR_Brain/QUARANTINE": {
  "arquivos": 1,
  "bytes": 1018
 },
 "BR_Brain/REFERENCIA_ILHA_ANALISE_20261026.md": {
  "arquivos": 1,
  "bytes": 3452
 },
 "BR_Brain/RETOMADA_BASE_MILITAR_20261108.md": {
  "arquivos": 1,
  "bytes": 2234
 },
 "BR_Brain/SCENE_SAVE_GOVERNANCE_V119_20261101.md": {
  "arquivos": 1,
  "bytes": 5782
 },
 "BR_Brain/TASKS.json": {
  "arquivos": 1,
  "bytes": 1832
 },
 "BR_Brain/TOOLS": {
  "arquivos": 1,
  "bytes": 5493
 },
 "BR_Brain/Team": {
  "arquivos": 60,
  "bytes": 318868
 },
 "BR_Brain/UNITY_IMPORT_V325": {
  "arquivos": 122,
  "bytes": 444443
 },
 "BR_Brain/VERSIONING.md": {
  "arquivos": 1,
  "bytes": 594
 },
 "BR_Brain/editor_live.json": {
  "arquivos": 1,
  "bytes": 324
 },
 "BR_Brain/model_probe_prompt.txt": {
  "arquivos": 1,
  "bytes": 54
 },
 "BR_Brain/model_probe_stderr_2.txt": {
  "arquivos": 1,
  "bytes": 497
 },
 "BR_Brain/model_probe_stdout_2.txt": {
  "arquivos": 1,
  "bytes": 10
 },
 "BR_Brain/next_task.json": {
  "arquivos": 1,
  "bytes": 285
 },
 "BR_Brain/qa_latest.json": {
  "arquivos": 1,
  "bytes": 500
 },
 "BR_Brain/scene_save_supervisor_live_v119.json": {
  "arquivos": 1,
  "bytes": 360
 },
 "BR_Brain/scratch": {
  "arquivos": 18,
  "bytes": 13826
 },
 "BR_Brain/scripts": {
  "arquivos": 238,
  "bytes": 720150
 },
 "BR_Brain/state.json": {
  "arquivos": 1,
  "bytes": 1828
 },
 "BR_Brain/state_live.json": {
  "arquivos": 1,
  "bytes": 822
 },
 "Tools": {
  "arquivos": 23,
  "bytes": 16986
 },
 "UNITY_MCP_OPERATIONS.md": {
  "arquivos": 1,
  "bytes": 2111
 },
 "bpy_call_00.py": {
  "arquivos": 1,
  "bytes": 328
 },
 "bpy_call_01.py": {
  "arquivos": 1,
  "bytes": 460
 },
 "bpy_call_02.py": {
  "arquivos": 1,
  "bytes": 269
 },
 "bpy_call_03.py": {
  "arquivos": 1,
  "bytes": 95
 },
 "bpy_call_04.py": {
  "arquivos": 1,
  "bytes": 416
 },
 "bpy_call_05.py": {
  "arquivos": 1,
  "bytes": 1969
 },
 "bpy_call_06.py": {
  "arquivos": 1,
  "bytes": 6507
 },
 "bpy_call_07.py": {
  "arquivos": 1,
  "bytes": 6411
 },
 "bpy_call_08.py": {
  "arquivos": 1,
  "bytes": 2017
 },
 "bpy_call_09.py": {
  "arquivos": 1,
  "bytes": 4791
 },
 "bpy_call_10.py": {
  "arquivos": 1,
  "bytes": 3735
 },
 "bpy_call_11.py": {
  "arquivos": 1,
  "bytes": 2496
 },
 "bpy_call_12.py": {
  "arquivos": 1,
  "bytes": 3252
 },
 "bpy_call_13.py": {
  "arquivos": 1,
  "bytes": 3775
 },
 "bpy_call_14.py": {
  "arquivos": 1,
  "bytes": 1032
 },
 "bpy_call_15.py": {
  "arquivos": 1,
  "bytes": 1474
 },
 "bpy_call_16.py": {
  "arquivos": 1,
  "bytes": 1030
 },
 "bpy_call_17.py": {
  "arquivos": 1,
  "bytes": 996
 },
 "bpy_call_18.py": {
  "arquivos": 1,
  "bytes": 1113
 },
 "bpy_call_19.py": {
  "arquivos": 1,
  "bytes": 687
 },
 "build_canonical_anime.py": {
  "arquivos": 1,
  "bytes": 19687
 },
 "calibrate_anime_character.py": {
  "arquivos": 1,
  "bytes": 19418
 },
 "calibrate_anime_v2.py": {
  "arquivos": 1,
  "bytes": 11012
 },
 "reconstructed_builder_script.py": {
  "arquivos": 1,
  "bytes": 6411
 },
 "setup_master_scene.py": {
  "arquivos": 1,
  "bytes": 18783
 },
 "upm_probe_err.txt": {
  "arquivos": 1,
  "bytes": 0
 },
 "upm_probe_out.txt": {
  "arquivos": 1,
  "bytes": 14
 }
}
Allowlist completa por caminho/sha256/categoria: metrics/gate-d-allowlist.json (3.002). Nenhuma recopia neste ciclo; nenhum projeto/Assets(exceto Shader-ferramenta)/Scenes/Prefabs/.blend/textura/audio/cache/credencial. Ressalva: espelho sozinho nao e standalone (+88 identicos no staging CYCLE-0001).
