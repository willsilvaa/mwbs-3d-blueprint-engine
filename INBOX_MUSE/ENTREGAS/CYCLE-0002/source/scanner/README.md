# Scanner — dois módulos, sem substituição
- Existente (intacto): MixarVarredura `mesh.mwbs_scan` — topologia/grupos, não destrutivo.
- Novo separado: `anatomical_proximity.py` — distância assinada BVH pele↔tecido por região,
  percentis, interseções, sem correspondência, classificação de bordas abertas.
- Sem promessa de correção automática: só medição. Definições versionadas em METRIC_DEFINITIONS.
