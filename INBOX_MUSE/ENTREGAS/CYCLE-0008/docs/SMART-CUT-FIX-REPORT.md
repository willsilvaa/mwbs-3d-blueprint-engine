# Gate A — Smart Cut mathematical correctness: PASS

Módulo evoluído (sem implementação paralela): `source/smart-cut/smart_cut_pattern_math.py`,
diff completo em `source/diff/smart-cut-cycle0007-to-cycle0008.diff`. Proveniência:
CYCLE-0007 `8f2a518c…` → CYCLE-0008 (hash no MANIFEST.json).

## A1 Orientação é gate duro
Defeito CYCLE-0007: `seam_pair_report()` retornava PASS com orientação idêntica
(só campo diagnóstico). Correção: convenção explícita — costuras pareadas
percorrem em **direções opostas** quando montadas (winding oposto nos loops
planos, após correspondência de endpoints/transform do chamador). Status
distintos: `PASS`, `HOLD_EASE_REQUIRED`, `FAIL_LENGTH_MISMATCH`,
`FAIL_ORIENTATION`, `FAIL_NOTCH_ORDER`, `FAIL_INVALID_LOOP`,
`HOLD_AMBIGUOUS_MAPPING`. Input nunca invertido silenciosamente: reversão só
como `suggested_mapping` com `requires_caller_acceptance=True`. Testes:
idêntica/oposta, start index invertido (offset cíclico), contagens desiguais,
offset cíclico, duplicados, degenerado, bowtie, mapeamento ambíguo (quadrado
regular empata 4 offsets → HOLD), notch count/order.

## A2 Distorção angular
`distortion_evaluate()` (avaliação, **não** solver): strain assinado
(l2−l3)/l3 adimensional, razão de área por face adimensional, **desvio angular
|ângulo2D−ângulo3D| em graus** por canto; percentis p50/p95/max/mean,
pior caso com face/canto, triângulos degenerados e medições inválidas contados
e reprovando o veredito. Triangulação determinística (fan, limitação côncava
declarada); triângulos correspondentes são contrato do chamador.
`develop_panel()` retorna `HOLD_NOT_IMPLEMENTED` — flatten/develop separado de
evaluate, sem vender avaliação como solver. Testes analíticos: planar/isométrico
(zero), stretch +10% conhecido, shear com desvio angular conhecido, degenerado.

## A3 Contratos de corte
Stitch line ≠ cut line (`cut_line_report`): direção do offset, joins miter
clampados (config), auto-interseção, colapso de feature estreita, orientação
preservada (offset CW não inverte mais silenciosamente). Notches: contagem/ordem
pareada + distância mínima a canto. Grão: só rotações permitidas
(`allowed_rotations_deg`, bias opcional); rotação proibida rejeitada.
Nesting: shelf/bounding-box **baseline heurístico, não ótimo global** — peças
rotacionadas, côncavas (área líquida), furos, grain-restricted por peça,
múltiplas larguras, placements auditáveis sem colisão. Tolerâncias todas em
`SmartCutConfig`/kwargs explícitos.

## A4 Evidência
36/36 testes PASS, duas vezes em workspaces temporários limpos, saídas
idênticas (logs em `logs/smartcut-run1.log`/`run2.log`, Python 3.12.3).
Limitações: sem solver de flattening, sem nesting industrial, fan triangulation
limitada, perfil de tecido real continua HOLD (nada inventado).
