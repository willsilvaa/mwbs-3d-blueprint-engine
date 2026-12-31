# Gate C — Fitting remediation: HOLD (candidatos rejeitados sem regressão)

Baseline reproduzido exato do estado CYCLE-0007 salvo (8 poses: 6 anteriores +
neutro_T + tronco_inclinacao; mesma régua/scanner, diff vazio). Tolerâncias
predeclaradas antes dos candidatos: pior-min não piorar >0,05 mm; casca
profunda, stretch>2 e negativos mesma-parte não aumentar; composto
(score+5·penalidade pior-min+2·profunda+0,01·BVH) melhorar.

Baseline (8 poses): score 24, pior-min −1,027 mm (suéter abaixado, 5 neg),
mesma-parte 3, stretch>2 =1 (suéter 700-701, 2,330×), BVH solidificado 2944
(profundas 10, rasas 29; nas 6 poses CYCLE-0007: 2628/10/29, idêntico),
profundos <−3 mm =0. Tronco: suéter min −0,697 mm (1 neg). Auto-interseção
base não-adjacente existe (suéter 65–239 pares/pose, calça 0–33) — classe
separada de garment-body e de casca, registrada nas métricas.

Candidato C8A (mascarado frac 0,35 cap 4 mm, alvo mesma-parte 3,75 mm,
stretch 1,65): pior-min −0,874 mm, BVH 2906, profunda 10, mas mesma-parte
3→4 e composto 73,44→78,06 → **rejeitado** (trade-off, preservado nas métricas).
Candidato C8B (weight smooth cava/axila 3×0,12 + mascarado gentil): pior-min
−1,031 mm (tronco piora), mesma-parte 4, composto pior → **rejeitado**.
Vencedor: nenhum; baseline restaurado (hashes das peças idênticos ao início).
Sem sculpt anatômico, sem escala global, corpo/filme/rig/roupas de produção
intactos; só cópia descartável.

Gate C **HOLD**: negativos mesma-parte, stretch 2,330×, BVH casca e
auto-interseção persistem; próximo salto continua rebuild local cava/axila
(topologia/pesos), não solver mascarado. Flap ombro direito: ver closes
antes/depois (estado restaurado = baseline). Topologia: ngons 0,
non-manifold 0, aberturas intencionais preservadas (métricas `antes/depois.pecas`).
