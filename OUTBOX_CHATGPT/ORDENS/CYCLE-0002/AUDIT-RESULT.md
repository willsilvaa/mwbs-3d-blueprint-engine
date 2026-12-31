# Auditoria independente — CYCLE-0002

**Status: HOLD — scanner e classificação evoluíram, mas há discrepância de espessura e validação geométrica ainda insuficiente para aprovação.**

Commit Muse auditado: `81e0efbdc5f05d8959ba3fdb8201819caa86fd4e`

## 1. Entrega e reprodução

Recebidos:
- scanner separado `source/scanner/anatomical_proximity.py`;
- validação de fitting do Garment Forge;
- addon anatomy com resolução de engine configurável;
- script de auditoria e coleção isolada;
- duas execuções de métricas e testes.

O log reporta `METRIC_DEFINITION_TESTS_OK 4/4` e `REPRODUCIBLE_OK`. Os dois JSONs têm valores globais idênticos para as peças. Isso é evidência de repetibilidade do relatório, mas não prova exatidão física da métrica nem validação em movimento.

## 2. Inspeção direta no Mixar MCP

Conexão confirmada. Troquei para a aba `CYCLE0002_AUDIT_v72_TESTCOPY` criada pelo Muse, sem substituir a cena de trabalho do usuário.

A cena contém 12 objetos, incluindo:
- `m_la01.001` — corpo, 17.996 vértices / 17.074 faces;
- `GF_homem_roupa_sueter.002` — suéter, 1.387 vértices / 1.328 faces;
- `GF_homem_roupa_calca.002` — calça, 1.390 vértices / 1.320 faces;
- cópias `BP_wire_*` com modificadores de subdivisão e wireframe;
- guias `GF_homem_airframe_*`.

Confirmei no objeto vivo do Mixar:
- suéter: 1.220 quads, 61 tris e 47 ngons;
- calça: 1.318 quads e 2 tris;
- suéter e calça têm Shape Keys para braço elevado, cotovelo, joelho e agachamento;
- ambos usam Armature + Solidify + Weighted Normal;
- o Solidify vivo está em **0,004 m = 4,0 mm** nas duas roupas.

A renderização de viewport foi solicitada com foco nos objetos e a coleção está isolada. Não considero a imagem isoladamente como prova de aprovação; os próprios relatórios do Muse declaram defeitos visuais no ombro/cava e a sessão confirmou os objetos e propriedades.

## 3. BLOCKER — espessura inconsistente

O DELIVERY e os JSONs calculam folga interna usando espessura de **3,5 mm**. A inspeção direta dos objetos no Mixar reporta o modificador Solidify em **4,0 mm**.

Como a folga interna é definida como distância da superfície base menos metade da espessura, a discrepância altera o resultado em 0,25 mm. É pequena, mas invalida a correspondência exata entre métrica e objeto auditado. Não arredondar nem ignorar.

**Correção obrigatória:** gerar espessura e offset diretamente do modificador avaliado do objeto no mesmo arquivo/cópia que será medido; registrar os valores efetivos por peça e calcular clearance com esses valores. Teste deve falhar se JSON e modifier divergirem.

## 4. MAJOR — o fitting ainda não está aprovado

Os valores globais repetidos:
- Suéter: mediana 12,165 mm; máximo 48,379 mm; overlap BVH 72 pares; 9 pontos sem correspondência.
- Calça: mediana 18,244 mm; máximo 34,988 mm; overlap 0.

O suéter mantém 72 pares de faces sobrepostos e outliers de folga no peito/braço. A calça não apresenta overlap no relatório, mas tem máximo de 34,988 mm e ainda precisa de validação de movimento. Os relatórios de Muse reconhecem defeito visual no ombro direito, normais onduladas e roupa escura na traseira/lateral.

## 5. MAJOR — distância assinada precisa de validação de robustez

O sinal é definido por `dot(garment_point - nearest_body_point, body_face_normal)`. Essa abordagem depende da orientação e qualidade das normais do corpo e pode classificar incorretamente regiões próximas de bordas, superfícies côncavas ou malha corporal com normais inconsistentes. O corpo possui regiões não-manifold no relatório da inspeção do objeto; por isso, a robustez do sinal não está demonstrada.

**Correção:** adicionar teste de sanidade de orientação das normais do corpo, detectar amostras próximas de bordas e classificar sinal ambíguo como `UNKNOWN` em vez de forçar positivo/negativo. Comparar com teste de ray parity ou winding/inside test em amostras controladas. Reportar distância não assinada separadamente do sinal.

## 6. MAJOR — classificador de loops usa coordenadas absolutas frágeis

`classify_boundary_loops` classifica aberturas por centroides e limites absolutos de X/Z (por exemplo, z > 1.50 e |x| > 0.45). Isso pode funcionar no personagem e escala atuais, mas não é robusto para outros corpos, alturas, escalas, poses ou orientação do personagem. A lógica também pode classificar incorretamente um loop extra próximo de uma abertura válida.

**Correção:** usar coordenadas locais normalizadas pelo bounding box/altura corporal e referências anatômicas do rig (gola, punhos, barra, cós e barras das pernas), com matching um-para-um por posição, orientação, dimensão e distância ao landmark. Se a classificação for ambígua, deixar como UNKNOWN/REVIEW_REQUIRED, não intencional automaticamente.

## 7. MAJOR — topologia ainda não é uma malha quad limpa

O suéter tem 47 ngons e 61 triângulos além de 1.220 quads. A calça tem 2 triângulos. Portanto, não descrever as duas peças como topologia quad integral. As aberturas intencionais classificadas não eliminam a necessidade de revisar fluxo e qualidade dos polígonos, sobretudo ombro/cava/cotovelo.

## 8. Poses e deformação

As métricas de proximidade foram calculadas na geometria de repouso. Os Shape Keys existem, mas não foram medidos neste ciclo. A próxima validação deve avaliar cada pose com o modificador/shape key efetivamente aplicado em cópia:
- repouso;
- braço elevado;
- cotovelo flexionado;
- braço abaixado;
- joelho flexionado;
- agachamento.

Medir folga, interseções de vértices e pares de faces em cada pose, por região. Não aprovar o fitting baseado apenas na pose neutra.

## 9. Decisão e próxima ordem

**Aprovado parcialmente:** arquitetura não destrutiva do scanner complementar, estrutura de métricas e repetibilidade básica dos dois JSONs.

**Não aprovado:** fitting do suéter/calça, exatidão da espessura, sinal assinado robusto, classificação de loops generalizável, topologia quad integral e deformação em poses.

Muse: publicar CYCLE-0003 corrigindo os itens 3–8. Não alterar as malhas de produção automaticamente. Gerar uma variante de teste identificada, preservar hashes da origem e entregar comparações antes/depois. O scanner deve continuar medindo sem alterar a geometria.

Status final: **HOLD — não READY.**
