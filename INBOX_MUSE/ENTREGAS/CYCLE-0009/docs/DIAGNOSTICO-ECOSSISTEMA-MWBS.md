# CYCLE-0009 §8 — Diagnóstico do ecossistema MWBS (resposta ao Marcelo)

Data: 2026-12-31 -03. Fontes: diagnóstico vivo via Bridge/Mixar/Brain MCP
(somente leitura), auditoria local do espelho + ciclos 0001–0008, gates
B/C/D deste ciclo. Estados usados exatamente: `INSTALLED`, `ENABLED`,
`SMOKE-TESTED`, `INTEGRATED`, `PRODUCTION-READY`, `HOLD`, `NOT PRESENT`.
Um estado nunca é inferido do outro.

## As 10 perguntas, respondidas direto

1. **O que está instalado?** Mixar 4.5.15 (base Blender 5.3) no PC, 38
   módulos de addon identificados (24 user 5.3 + 13 core + 1 extensão),
   Bridge v0.3.1 com 33 ferramentas, Brain indexado com 65.336 entradas/
   26 categorias, espelho tools-only na VM (3.002 arquivos). `INSTALLED`.
2. **O que está habilitado?** 26 addons habilitados no Mixar, incl.
   MBLab, garment_forge, mwbs_blueprint_anatomy, mwbs_brain, família hair
   v432–v468, extensão mwbs_multiview_sdf. 13 módulos hair legados
   instalados e NÃO habilitados. `ENABLED` parcial.
3. **O que foi testado de verdade (smoke)?** Catálogo Mixar vivo: 90
   ferramentas (51 leitura/39 escrita); operadores bpy enumerados com
   poll (garment_forge 15, mwbs 51, mbast/MBLab 88, mixar 283); Smart Cut
   math 36/36 reexecutado; scanner/fitting medindo 8 poses nos ciclos;
   espelho SHA-256 3.002/3.002 + AST 356/356 + imports puros OK.
   `SMOKE-TESTED` nessas peças — poll ≠ funcionamento completo.
4. **O que está integrado em código?** Só um pipeline executável ponta a
   ponta: scanner (`anatomical_proximity`) → `fitting_validation` →
   audit no Mixar. Smart Cut NÃO é importado pelo audit/scanner; não há
   adapter scanner→Smart Cut nem Smart Cut→extrusão Garment Forge. A
   integração restante é documento/mapa, não código. `INTEGRATED` parcial.
5. **O que está pronto para produção?** Nada do fluxo personagem/roupa:
   fitting HOLD em todos os ciclos 0001–0009, skin-film sem adaptador
   aprovado, piloto/export/promoção NOT AUTHORIZED. `PRODUCTION-READY`:
   nenhum item deste ecossistema de blueprint.
6. **Mixar/addons estão saudáveis?** Operacional, com divergências:
   catálogo 90 × `mixar_status.tool_count` 79; Bridge list-tools 33 ×
   permissions 31; árvores de addon 5.2 (46 entradas) e 5.3 (27)
   coexistindo; `mwbs_brain` habilitado sem arquivo localizado nas pastas
   listadas; ops hair legadas registradas por addon habilitado mesmo com
   módulos homônimos desligados (risco de bl_idname duplicado ao ligar).
7. **Brain está completo e utilizável?** Índice vivo completo (65.336),
   read-first/gates presentes; busca multitermo retorna 0 (termo único
   funciona); Garment Forge duplicado no Brain sem fonte canônica
   declarada; espelho na VM não é standalone (faltam 88 arquivos que só
   existem no staging do CYCLE-0001).
8. **Scanner + wireframe funcionam?** Scanner de fitting dos ciclos:
   implementado, puro (stdlib), congelado desde o 0004, medindo de
   verdade. Wireframe-guia: artefato de cena (`BODY_WIREFRAME_GUIDE`,
   276.437v, sem armature), não algoritmo versionado; guia dentro da
   pele em pose neutra — uso para projeção proibido até o Gate B passar.
   No Brain, scanner/wireframe são protótipos de nov/2026.
9. **Garment Forge + Smart Cut geram roupa?** Não. Garment Forge do
   Brain é protótipo (builder nunca promovido); ciclos implementaram o
   juiz (medição/validação), não um gerador novo. Smart Cut: matemática
   pura implementada e testada (Gate A PASS no 0008), mas
   `develop_panel()` segue `HOLD_NOT_IMPLEMENTED` como solver completo e
   não há operador smartcut exposto no Mixar (0 ops). Alfaiataria
   integrada: `HOLD`.
10. **Unity/MCP e espelho estão ligados?** Unity MCP: estado vivo NÃO
    confirmado (helper bloqueia `unity_session`; compatível com OFF,
    sem prova direta; não ativar sem gate). Espelho tools-only: cópia
    concluída e reconciliada (Gate D deste ciclo), só
    ferramentas/algoritmos, nenhum projeto; canônico Windows intacto.

## Tabela instalada × habilitada × testada × integrada × produção

| Capacidade | Instalada | Habilitada | Testada | Integrada | Produção | Estado |
|---|---|---|---|---|---|---|
| Bridge MCP (33 tools) | sim | sim | sim (vivo) | sim | não | `SMOKE-TESTED` |
| Mixar 4.5.15 / catálogo 90 | sim | sim | sim (leituras) | parcial | não | `SMOKE-TESTED` |
| Addons (38 mód.) | sim | 26/38 | poll parcial | parcial | não | `ENABLED` |
| MBLab (88 ops) | sim | sim | poll | parcial | não | `ENABLED` |
| Brain índice 65.336 | sim | sim | busca termo único | leitura | não | `SMOKE-TESTED` |
| Scanner fitting (ciclos) | sim | n/a | sim 8 poses | sim→validação | não | `INTEGRATED` |
| Wireframe-guia cena | sim | n/a | medido | não | não | `HOLD` |
| Garment Forge builder | sim | sim (15 ops) | poll | não | não | `HOLD` |
| Smart Cut math | sim | sem operador | 36/36 | não | não | `SMOKE-TESTED` |
| Smart Cut solver/piloto | não | não | não | não | não | `NOT PRESENT` |
| Fitting roupa | sim | n/a | medido | sim | não | `HOLD` |
| Unity MCP | presente no Bridge | não confirmado | não | não | não | `HOLD` |
| Espelho tools-only VM | sim | n/a | SHA+smoke | leitura | não | `SMOKE-TESTED` |
| Agents (284) | sim | OFF | status | não | não | `INSTALLED` |

## 5 maiores problemas
1. Fitting HOLD persistente: clearance negativo na cava/axila, stretch
   >2×, BVH de casca e flap de ombro — sem piloto até B e C passarem.
2. Skin-film sem adaptador validado: guia dentro da pele; projeção
   Smart Cut bloqueada.
3. Ilhas sem integração em código: scanner→Smart Cut→extrusão não
   existe; Smart Cut sem operador no Mixar.
4. Duplicações sem fonte canônica: Garment Forge 2× no Brain, 80 grupos
   de hash duplicado no espelho, árvores de addon 5.2+5.3, ops legadas
   registradas por outro addon.
5. Divergências de inventário: 90×79 ferramentas, 33×31 Bridge,
   `mwbs_brain` sem origem localizada, Unity sem prova de estado,
   espelho incompleto sozinho (+88 no CYCLE-0001).

## 3 melhorias de maior valor
1. Fechar B+C com evidência (sweep de offset + rebuild local da cava
   deste ciclo) antes de qualquer piloto — é o gargalo de tudo.
2. Criar o adapter scanner→Smart Cut→extrusão como código testado,
   ligando as ilhas que hoje só se falam por documento.
3. Declarar fonte canônica do Garment Forge, aposentar duplicadas/
   legados 5.2 e reconciliar inventários (90/79, 33/31, mwbs_brain).

## Resposta direta
Não, Marcelo: o ecossistema ainda **não é coeso nem operacional de
ponta a ponta** — é um conjunto de ferramentas parcialmente integradas,
com peças fortes e testadas (Bridge/Mixar/Brain, scanner, Smart Cut
math, espelho reconciliado) e o elo central (guia→molde→roupa validada)
em HOLD. Nada aqui está pronto para produção.
