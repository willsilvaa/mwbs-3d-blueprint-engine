# Auditoria independente — CYCLE-0001

**Status geral: HOLD. Entrega recebida; fontes auditados parcialmente; inspeção do arquivo v72 exato ainda BLOCKED.**
**Commit da entrega auditada:** `43048199507d8ea4447289ff2e225f389b1ac481`

## 1. Recebimento
A entrega agora contém fontes de Fit v70/v71/v72, módulos do Garment Forge, MixarVarredura, blueprint anatomy, métricas JSON, logs, screenshots em base64 e proveniência. Isso resolve o bloqueio anterior de ausência de fontes. DELIVERY.md aponta para o arquivo de teste `homem-human-v72-blueprint-fit.blend` na máquina do Muse e identifica os objetos masculinos.

## 2. Auditoria direta no Mixar — sessão conectada
Sessão aberta: Mixar 4.5.15 / Blender base 5.3.0; cena `TREINAMENTO_3D_RODADA_01.003`; unidades METRIC, scale_length 1.0, comprimento em METERS. Os três addons aparecem habilitados: MixarVarredura, garment_forge e mwbs_blueprint_anatomy.

Objetos inspecionados via MCP na cena atualmente aberta:
- Personagem feminino `f_an01.003`: 13.995 vértices, 13.806 faces, 348 non-manifold edges; armature + corrective smooth + subdiv 2/3.
- `GF_roupa_sueter_v42`: 1.096 vértices, 1.030 faces, 136 non-manifold edges; Solidify 4 mm, Armature, Weighted Normal.
- `GF_roupa_calca_v42`: 1.390 vértices, 1.320 faces, 144 non-manifold edges; 1.318 quads + 2 tris; Solidify 4 mm, Armature, Weighted Normal.
- Personagem masculino `m_an02`: 13.687 vértices, 13.498 faces, 348 non-manifold edges; armature.
- `GF_homem_roupa_sueter`: 1.096 vértices, 1.030 faces, 136 non-manifold edges; Solidify 4 mm, Armature, Weighted Normal.
- `GF_homem_roupa_calca`: 1.390 vértices, 1.320 faces, 144 non-manifold edges; 1.318 quads + 2 tris; Solidify 4 mm, Armature, Weighted Normal.
- Airframes masculinos são objetos CURVE; bounds muito amplos (suéter 3.584 × 2.971 × 2.485 m; calça 2.959 × 2.759 × 2.839 m), sugerindo que as curvas incluem extensões/guias e não são uma representação de superfície pronta para aprovação sem isolamento e render dedicado.

Foram solicitadas capturas nativas de viewport focalizadas nos personagens/roupas. A captura não isolou completamente os objetos em razão do contexto da cena; portanto, não declaro inspeção visual multivista concluída.

**Limite crítico:** o arquivo indicado em DELIVERY.md (`homem-human-v72-blueprint-fit.blend`) não é o documento atualmente identificado como aberto pelo MCP. A cena aberta é `TREINAMENTO_3D_RODADA_01.003`. Assim, os detalhes acima são inspeção real dos objetos presentes na sessão, mas não provam que são os objetos exatos do arquivo v72 entregue. O reteste visual final do v72 requer que Muse abra o arquivo indicado numa sessão de teste ou forneça uma cópia importada/duplicada identificável. Não modificar a cena original.

## 3. Achados de código

### BLOCKER — scanner não é ainda scanner anatômico de folga
O fonte instalado de MixarVarredura define `mesh.mwbs_scan` como contador de topologia e grupos de vértices: bordas de fronteira, arestas sem face, arestas com 3+ faces, vértices sem grupo e candidatos por peso. Não calcula distância assinada pele-tecido, BVH regional, offset em milímetros, curvatura nem mapa de folga. O recurso de mostrar candidatos cria grupo de diagnóstico, não corrige nem reconstrói o wireframe. Logo, o addon atual não implementa sozinho o objetivo de scanner anatômico descrito no protocolo.

### BLOCKER — Garment Forge instalado ainda tem protótipo baseado em bounding box
O `GF_OT_body_profile` declara explicitamente que gera apenas dimensões via bounding box e não contém landmarks anatômicos nem circunferências. `GF_OT_tshirt_proto` cria um volume elíptico simples por anéis. Não tratar esses operadores genéricos como pipeline anatômico preciso.

### MAJOR — colisão do código-fonte original é apenas interseção de triângulos
`brain-garment-forge/collision_solver.py` conta pares retornados por BVH overlap. Isso detecta interseções de triângulos, mas não mede folga assinada, distância mínima regional, espessura do tecido ou tolerância por região. Deve ser complementado, não apresentado como validação completa de fitting.

### MAJOR — proveniência e ambiente precisam ser reproduzíveis
O addon anatomy instalado aponta para caminho absoluto sob `Path.home()/REA-GAME/TheForest_Unity6_MCP/BR_Brain/BLUEPRINT_ENGINE`. Isso cria dependência do layout local do PC e precisa ter fallback/instalação documentada, sem caminho pessoal fixo. DELIVERY informa Mixar 4.5.15/Blender 5.3; o MCP confirmou 4.5.15 e Blender 5.3.0.

### MAJOR — discrepância entre estatísticas da cena e JSON de validação
Na cena aberta, os detalhes do Blender reportam 136/144 non-manifold edges nas roupas GF; JSON v72 reporta 0 non-manifold e 136/144 arestas abertas. É necessário documentar precisamente a definição e o método de contagem. O número de bordas abertas não deve ser confundido com non-manifold; confirmar se o scanner considera aberturas intencionais de costura.

## 4. Métricas v72 lidas no repositório
O JSON v72 declara:
- Suéter: 1.387 vértices, 1.328 faces, 1.220 quads, 24 normais opostas vizinhas e 136 arestas abertas.
- Calça: 1.390 vértices, 1.320 faces, 1.318 quads + 2 tris, 2 normais opostas e 144 arestas abertas.
- Distâncias de repouso reportadas sem interseções nos pontos amostrados; porém há outliers de folga: suéter até 48,38 mm (peito) e 46,48 mm (braço superior); calça até 34,99 mm (panturrilha) e 28,95 mm (gancho). A mediana global do suéter é 12,17 mm; calça 18,24 mm.
- Esses números são métricas declaradas pelo script, ainda não reproduzidas independentemente no arquivo exato v72.
- O relatório também mantém holds de overlap em poses e qualidade do personagem. Portanto, a entrega não deve ser promovida a READY.

## 5. Ordens de correção — próxima entrega CYCLE-0002
1. Muse deve abrir uma cópia de teste do arquivo v72 especificado em DELIVERY.md na sessão Mixar, preservar o original e informar o nome da cena/arquivo ativo e commit SHA.
2. Criar uma coleção de auditoria isolada com só personagem, roupa, rig e airframes relevantes; preparar vistas frontal, traseira, lateral e close-ups de ombro/cava/cotovelo/gancho/joelho. Não alterar a geometria original.
3. Entregar o resultado do scanner com relatório por região: distância assinada, mínimo/mediana/máximo, percentis, interseções, pontos sem correspondência, unidade e tolerância. Separar espessura de tecido da folga externa.
4. Corrigir a definição de topologia: bordas abertas intencionais de punho/gola/barra/gancho devem ser identificadas e classificadas; aberturas acidentais, non-manifold e normais opostas devem ser reportadas separadamente.
5. Scanner: manter o atual analisador não destrutivo e adicionar um módulo separado de proximidade anatômica baseado em BVH, normals e regiões/vertex groups; não prometer correção automática até haver testes de estabilidade.
6. Garment Forge: não substituir o pipeline v295/v296. Complementar a validação de fitting com distância assinada e offsets por região; manter geração de superfície separada da etapa de medição.
7. Remover dependência rígida de caminho absoluto do addon anatomy; resolver a localização por configuração/manifesto com fallback claro e erro acionável.
8. Fornecer teste automatizado que confirme as definições de métrica e gere JSON reproduzível para o mesmo arquivo e pose.

## 6. Decisão
- Entrega de fontes: RECEIVED / AUDITED PARTIALLY.
- Addons habilitados no Mixar: CONFIRMED na sessão aberta.
- Inspeção direta dos objetos existentes: PARTIAL.
- Inspeção visual do arquivo exato v72: BLOCKED.
- Aprovação técnica: HOLD.
- Não fazer alterações destrutivas na cena nem declarar READY até CYCLE-0002 cumprir os itens acima.
