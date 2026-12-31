# Scanner de proximidade anatômica — CYCLE-0004 (definições v3)
Módulo separado e não destrutivo; só mede. Correções da ordem CYCLE-0004
(commit 5808e80) sobre o CYCLE-0003:
- **Assignment de loops ÓTIMO** (DP exato sobre subconjuntos de landmarks,
  dummy UNKNOWN no custo máximo), não greedy. O CYCLE-0003 dizia
  "um-para-um por custo global" mas o código era greedy sobre pares —
  corrigido código e doc. Greedy pode roubar landmark de loop sem
  alternativa; DP minimiza o custo total exatamente. Limite declarado:
  exponencial no nº de landmarks (poucos: 3–4), polinomial nos loops.
- **bbox usado no custo** (antes só normalizava o centroide reportado):
  distância em espaço bbox-normalizado + diagonal da bbox do loop vs
  esperada + aspecto da bbox (bbox_size ordenado/diagonal) vs esperado.
- **Contato vs penetração** (`classify_contact`): CONTATO_ESPERADO só se
  parte do corpo diferente da coberta pela região da peça E profundidade
  ≥ −3 mm; mesma parte ou profundo = PENETRACAO. Contagens raw sempre.
Mantido do CYCLE-0003: espessura+offset do modifier Solidify do objeto
medido exato (teste falha se JSON divergir — 4,0 mm dos `.002` vivos não
passa como 3,5), distância não assinada separada, sinal UNKNOWN perto de
borda/tangente/divergência de ray parity, topologia quad/tri/ngon por
região, poses avaliadas na cópia com shape keys dirigidas + armature.
Testes adversariais em `tests/test_cycle0004.py`: greedy-fails, ótimo
exaustivo, escala 0,5×/2×, translação, rotação, duplicados, missing,
ambíguo, bbox no custo, contato/penetração.
