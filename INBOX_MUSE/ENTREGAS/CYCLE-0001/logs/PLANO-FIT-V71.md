# Plano — correção crítica de fit anatômico (pensar antes de agir)

Data: 2026-12-30. Base: `homem-human-v70-blueprint.blend` no PC.
Nova versão alvo: v71, sem apagar v64–v70.

## Pre-flight / varredura
- `visao.py --peca "correcao critica fit anatomico distancia pele roupa blueprint engine"`
  executado e painel lido (`../visao-fit-saida.txt`): Bridge conectado,
  Brain ativo (65.336 entradas), Mixar GUI fechado (diálogo GPU conhecido),
  rota Mixar headless Cycles CPU via Bridge/MCP, custo zero.
- Brain consultado: V294 (scanner T, BVH, pesos limitados por região,
  QA de colisão em poses), V298 (roupa conectada, cloth, folga mediana
  12,7–14,7 mm, zero overlaps BVH), V295/V296 (extrusão por loops).
  Busca `shrinkwrap` vazia declarada.
- Skills relidas: motion, visão de ferramentas, processo 3D.

## Hipótese de causa (a provar na auditoria)
A roupa `GF_homem_roupa_*` nasceu no script `roupa_homem.py` sobre o corpo
anime `m_an02`, com perfis elípticos escalados (KZ/KX/KY) e folgas
declaradas de 18–36 mm; os vértices/faces atuais (1096/1390) são os mesmos.
Depois o corpo foi trocado para `human_male_base + m_la01` sem reconstruir
a roupa sobre a anatomia real. Resultado esperado: invólucro elíptico
inflado, ombreiras, manchas de pele onde a elipse cruza o corpo humano.

## Método escolhido
1. Auditar v70: objetos, modificadores, grupos/pesos, rig hierarquia,
   distâncias assinadas pele–roupa por região (BVH closest point) antes.
2. Corrigir a geometria de origem (malha base da roupa, rest space):
   projeção para a superfície anatômica real por região, com folga-alvo
   configurável por região (sem offset uniforme), suavização topológica
   para não copiar relevo nem criar dobras, espessura (solidify) separada
   da folga. Preservar topologia, materiais, UV, costuras e pesos;
   retransferir pesos do corpo humano por região se a auditoria mostrar
   pesos do corpo anime.
3. Regiões e faixas-alvo iniciais (suéter regular de tricô / jeans reto),
   a ajustar pelos números e pela imagem:
   tronco/peito/abdômen/costas 10–20 mm; ombros 8–18; braços 8–18;
   antebraços 7–16; cotovelos 8–18; quadril 10–20; coxas 10–22;
   joelhos 9–20; panturrilhas 9–20; tornozelos 8–18.
   Faixa = distância da superfície interna (base − meia espessura).
4. Diagnóstico verde/amarelo/vermelho/azul frontal/lateral/traseira/3D.
5. Validação automática por região + topologia/normais + deformação em
   poses (braço elevado, cotovelo, joelho, agachamento, marcha) +
   exportação/leitura Mixar (salvar v71, reabrir, conferir objetos/dados).
6. 12 painéis A–L da mesma geometria/pose neutra documentada; C = frame
   de marcha identificado. Antes/depois lado a lado.
7. Estado só READY com testes A–H aprovados e imagem limpa; senão
   HOLD/WARNING/BLOCKED com evidência.

## Limites declarados desde o plano
- Personagem segue 53/100 de qualidade; fit correto não promove o boneco.
- Cloth simulation só se a deformação por skinning falhar nos testes;
  cache novo exigiria versão própria (V298).
- Sem ComfyUI/Blender/FreeCAD; nada para a Zora; nenhuma versão apagada.
