# Plano — Blueprint Engine fit v72 (pensar antes de agir)
Data: 2026-12-30. Base PC: `homem-human-v71-blueprint-fit.blend`. Alvo: `homem-human-v72-blueprint-fit.blend`, sem apagar v71 nem anteriores.

## Pre-flight (executado antes de construir)
- `visao.py --peca "cava manga colisão pose roupa personagem"` rodado e painel lido (saída em `visao-preflight.txt`): Bridge CONECTADO v0.3.1 win32, Brain BRAIN_ACTIVE 65.336 entradas, Mixar GUI fechado (catálogo/addons não listados via MCP; bloqueio declarado no painel) → rota Mixar headless via Bridge/MCP, custo zero, sem clique, sem ComfyUI/Blender/FreeCAD, nada para Zora.
- Relatório v71 lido inteiro: HOLD por (1) aba raiz manga direita, (2) overlaps em poses G medidos (neutra suéter 1157; braço_elevado 5666/2250; cotovelo 3181; joelho 1616 calça; agachamento 1195/3197; marcha f30 1821/1538; corrida f60 1930/2113), vértices dentro até 184.
- Folha G v71 e close de ombros abertos e inspecionados: pele vaza em cotovelos, virilha, joelho interno, ombro; aba triangular na raiz da manga direita; pose "braco_elevado" da v71 na verdade abaixa os braços junto ao corpo (sinal a confirmar no probe — corrigir a definição da pose se confirmado, declarando).
- Brain/garment_forge via `brain_session`: V294 (BVH, pesos por região, QA colisão em poses), V296 (manga extrudada da borda do furo na MESMA malha, 1 componente, 0 normais inconsistentes), V298 (stack Armature→Cloth→Subsurf→Solidify, corpo colisor cópia Armature→Collision thickness_outer 3mm, cloth quality7/mass.18/tension12/compression12/shear5/bend.45/air1.2, collision gap4mm quality5, support pin gola/ombros/punhos, bake, BVH 0 overlaps; se mudar topologia, nova versão e recalcular cloth). Buscas "cloth collision garment" e "cava manga" vazias declaradas.

## Hipóteses a provar no probe (antes de corrigir)
1. Aba = poucos vértices/faces da raiz da manga direita deslocados/flipados (7 normais opostas no suéter) — assimetria mensurável contra a manga esquerda espelhada.
2. Overlaps em pose = skinning LBS sem colisão: stack atual Solidify→Armature→WeightedNormal; nenhuma guarda empurra a roupa para fora da pele fora do repouso.
3. Parte dos overlaps pode vir de faces cruzando pele convexa entre vértices (densidade baixa 1096/1390) — vértices fora não bastam; medir tri-tri.

## Método (sistema existente, sem sistema paralelo, sem apagar)
1. Probe descartável na v71 (sem salvar): objetos/modificadores/ordem, pose de repouso e sinal real de elevação do braço, vértices da aba (normais opostas + assimetria espelho + spike), zonas anatômicas dos vértices dentro por pose G, disponibilidade real no Mixar headless de Shrinkwrap OUTSIDE_SURFACE e Cloth/Collision (propriedades bpy).
2. Reconstruir transição cava/manga proceduralmente na malha existente (1 componente, mesma malha — V296): corrigir anel da raiz da manga direita por simetria com a esquerda + fairing laplaciano constrangido à folga anatômica (BVH, faixas v71), gradiente de pesos clavícula→upperarm na raiz, normais recalculadas; preservar cópias `*_v71_preservado` ocultas. Medir assimetria e normais opostas antes/depois.
3. Colisão em pose — testar candidatos em cópias descartáveis e escolher por medição (overlaps tri-tri + vértices dentro + imagem), não por preferência:
   a. Guarda contínua: reordenar stack p/ Armature→(Subsurf simples densidade)→Shrinkwrap OUTSIDE_SURFACE offset mm contra corpo avaliado→Solidify 3,5mm→WeightedNormal (solidify por último como V298). Só move vértice dentro da pele; funciona em qualquer pose/animação sem bake.
   b. Cloth V298: colisor cópia do corpo, pin de suporte, bake de sequência de poses; válido só p/ timeline bakeada, risco em saltos de pose.
   c. Correção por pose (shape keys corretivos dirigidos) se (a)/(b) falharem.
   Combinar com folga extra localizada nas zonas de flexão (axila, cotovelo interno, virilha, atrás do joelho, cintura) e suavização de pesos nas juntas se a medição pedir — sem inflar o fit de repouso aprovado.
4. Validação G completa antes/depois nas MESMAS poses e régua da v71 (neutra, braço elevado — sinal corrigido se o probe provar, cotovelo, joelho, agachamento, marcha f30, corrida f60): overlaps tri-tri, vértices dentro, mín/mediana mm por peça; diagnóstico distância verde/amarelo/vermelho/azul; painéis mesma geometria; multivista abrindo imagens; autocrítica.
5. Salvar v72 no PC (`blueprint-fit-v72/` p/ renders/JSON/GLB), entregas locais em `fit-v72/`: antes/depois, folha testes G, validação JSON, relatório MD.
6. Estado só READY com G sem overlaps/vértices dentro E imagem limpa multivista; senão HOLD/WARNING/BLOCKED com defeitos declarados. Script limita a WARNING; READY só após vistoria visual.

## Limites declarados
- Personagem segue qualidade baixa (53/100 histórico); fit/colisão corretos não promovem o boneco.
- Tênis/solas deslocados pré-existentes fora de escopo, não mexidos.
- Cloth bakeado, se escolhido, não cobre poses fora da timeline bakeada — declarar.
