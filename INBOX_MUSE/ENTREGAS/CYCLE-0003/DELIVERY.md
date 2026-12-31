# DELIVERY — CYCLE-0003
- Cycle ID: CYCLE-0003
- Correction Order atendida: `OUTBOX_CHATGPT/ORDENS/CYCLE-0002/AUDIT-RESULT.md` (commit `26a1398`), itens 3–8, lida integralmente.
- Data/autor: 2026-12-31 -03, Muse (Optimus). Mixar headless via Bridge MCP, custo zero; pre-flight de visão em `logs/visao-preflight.txt` (Bridge conectado, Mixar ativo 90 ferramentas, Brain ativo).
- Status: **READY_FOR_AUDIT (entrega); fitting/geometria HOLD** — fitting NÃO aprovado. Scanner só mede; nenhuma malha de produção alterada.
- Arquivo medido: cópia de teste `homem-human-v72-blueprint-fit_CYCLE0003_TESTCOPY.blend` derivada do original `homem-human-v72-blueprint-fit.blend`, sha256 do original `ed56f1f08cab2ae5b65d6dc12b95840e6a362cbdcedeb8abeb484fb98cf0548a` idêntico antes/depois (`original_preserved_final: true`); hash de geometria (vértices+shape keys+faces) de corpo/suéter/calça idêntico antes/depois (`geometry_unchanged_producao: true`). Cena `CAND_human-la`, METRIC scale 1.0.

## Item 3 — espessura/offset direto do modifier avaliado
- Lidos do Solidify do objeto medido, na mesma cópia, por peça: suéter **3,5 mm, offset 0,0**; calça **3,5 mm, offset 0,0** (`solidify_efetivo`, deslocamento interno −1,75 mm / externo +1,75 mm). Fórmula geral verificada empiricamente no Mixar (plano de teste): offset −1 = casca para dentro, 0 = centrada, +1 = para fora; `inner_clearance = signed_base + thickness*(offset−1)/2`.
- A divergência 3,5 (arquivo/JSON) × 4,0 mm (objetos vivos `.002` na aba de auditoria) é de **identidade de objeto**, não do JSON: no arquivo v72 e na cópia medida o modifier é 3,5 mm. Se o objeto vivo a 4,0 mm for a referência, a folga interna cai exatamente **0,25 mm** (quantificado na variante de teste).
- Teste de divergência: `assert_modifier_matches_json` falha se espessura/offset do JSON divergirem do modifier (teste cobre o caso 4,0 mm); a auditoria executa essa conferência na cópia e o teste reproduzível confere o JSON entregue.

## Item 4 — fitting não aprovado, medido e reportado
Fitting segue **HOLD** em todas as poses para o suéter e na maioria para a calça (tabela no item 8). Outliers e overlaps persistem; nada foi corrigido automaticamente.

## Item 5 — sinal assinado robusto
- Distância **não assinada** reportada separada (`geral_distancia_nao_assinada` e por região); sinal só entra na folga quando conhecido.
- Sanidade do corpo `m_la01` (17.996 vértices/17.074 faces): 1.554 arestas de borda (1 face), 0 non-manifold (3+), 463 pares adjacentes de normais opostas — confiança do sinal REDUZIDA, declarada no JSON.
- Amostra perto de borda do corpo (<8 mm), direção quase tangente à face (|dot|<0,15) ou divergência ray-parity × normal ⇒ **UNKNOWN**, nunca forçado. Nas poses, nenhum vértice de roupa caiu nesses critérios (distância mínima a borda do corpo: suéter ~32,8 mm, calça ~450–519 mm; unknown=0 medido, não presumido).
- Amostras controladas (centro de face do corpo ± normal, 462 por offset, ray parity 6 direções): +20 mm → 354 concordam / 54 discordam / 54 unknown; +3 mm → 326/36/100; −20 mm → 297/107/58. Ou seja: mesmo com parity, o sinal erra em parte relevante das amostras (normais/partes vizinhas do corpo) — evidência de que o sinal atual **não é robusto o bastante para aprovar fitting**; mantido como medição com UNKNOWN, sem promover.

## Item 6 — classificador de loops normalizado + landmarks
- Coordenadas normalizadas por bbox/altura do corpo (altura 1,831 m) + landmarks do rig (neck, hand_L/R, pelvis, foot_L/R) com posição/orientação (normal do loop por Newell)/dimensão/distância; matching **um-para-um** por custo global; ambíguo/custo alto/sem landmark livre ⇒ UNKNOWN/REVIEW_REQUIRED (teste com loop extra junto à barra válida e loop acidental: ambos UNKNOWN; invariância de escala 0,5×/1×/2× testada).
- Resultado: suéter gola 48 + punho_L 20 + punho_R 20 + barra 48, todos MATCH_UM_PARA_UM (custos 0,021–0,057), 0 unknown; calça cós 48 + barra perna L/R 48+48, custos 0,049–0,074, 0 unknown. Nenhuma abertura esperada faltando.

## Item 7 — topologia honesta + variante de teste
- Suéter: 1.220 quads + **61 tris + 47 ngons** (todos pentágonos) — **não é topologia quad integral**. Tris por região: braço superior 48, costas 7, peito 4, ombro 2. Ngons por região: braço superior 14, **ombro 13**, cotovelo 6, peito 6, abdômen 4, costas 4 — fluxo ombro/cava/cotovelo é onde a topologia concentra tris/ngons e precisa de revisão manual; produção **não** alterada automaticamente.
- Calça: 1.318 quads + 2 tris (gancho) + 0 ngons — também não integral.
- Variante de teste identificada na cópia (`VAR_TESTE_CYCLE0003_<peça>_triangulate_solidify4mm`, antes/depois no JSON): triangulate elimina ngons ao custo de virar tudo triângulo avaliado (suéter 5.556 tris; calça 5.564) e Solidify 4,0 mm desloca a folga interna em −0,25 mm. É quantificação, não recomendação de produção.

## Item 8 — poses com shape key/modifier aplicado em cópia
Armature + shape keys dirigidas avaliadas por depsgraph na cópia (valores efetivos no JSON: elevado/cotovelo/agachamento = 1,0 na pose alvo; joelho 0,857 e agachamento 0,469 na pose de joelho, pelo driver). Região pelo vértice em repouso. Folga interna conhecida (min/mediana/max mm), interseções de vértices, pares de faces BVH base/solidificado, por região no JSON:

| pose | peça | min | mediana | max | vért. inters. | pares base/shell | veredito |
|---|---|---|---|---|---|---|---|
| repouso | suéter | −0,269 | 11,960 | 39,230 | 1 | 81/167 | HOLD |
| repouso | calça | 7,526 | 18,244 | 34,988 | 0 | 0/0 | WARN |
| braço elevado | suéter | −4,547 | 12,785 | 69,787 | 2 | 65/130 | HOLD |
| braço elevado | calça | 7,526 | 18,244 | 34,988 | 0 | 0/0 | WARN |
| cotovelo flexionado | suéter | −19,190 | 13,174 | 36,329 | 24 | 239/501 | HOLD |
| cotovelo flexionado | calça | 7,526 | 18,244 | 34,988 | 0 | 0/0 | WARN |
| braço abaixado | suéter | −30,112 | 11,399 | 32,085 | 126 | 479/962 | HOLD |
| braço abaixado | calça | −15,059 | 18,180 | 34,988 | 36 | 290/543 | HOLD |
| joelho flexionado | suéter | −3,267 | 13,076 | 45,097 | 3 | 70/148 | HOLD |
| joelho flexionado | calça | −1,620 | 17,975 | 34,988 | 3 | 20/100 | HOLD |
| agachamento | suéter | −8,638 | 13,069 | 63,746 | 12 | 92/204 | HOLD |
| agachamento | calça | −5,565 | 17,748 | 34,988 | 21 | 59/269 | HOLD |

- Antes/depois vs CYCLE-0002 (geometria de repouso local): suéter mediana 12,165/max 48,379/overlap 72 → repouso neutro avaliado mediana 11,960/max 39,230/overlap base 81 (definição de pose diferente, declarada); calça idêntica no repouso (7,526/18,244/34,988, overlap 0), confirmando a régua.
- Limitação declarada: distância é contra o corpo inteiro; em braço abaixado parte das interseções da calça (cós/quadril) é contato de braço/mão com a peça, não só perna. Sem correspondência = 0 em todas as poses.
- Imagens `images-base64/` (10 JPEG base64 + manifesto sha256): 6 poses + closes ombro/cava elevado, cotovelo, gancho agachamento, joelho. Defeitos visíveis declarados: ponta/aba de pele no ombro direito em todas as poses, espinho no cotovelo flexionado, rasgos/espinhos no gancho em agachamento, listras de normais no ombro/cava. HOLD visual mantido.

## Testes
`tests/test_cycle0003.py`: **7/7** (espessura/offset, divergência JSON×modifier falha, sinal UNKNOWN, loops normalizados/escala, loop extra/ambíguo UNKNOWN, offsets de fitting, resumo) + `REPRODUCIBLE_OK` run1×run2 (mesmo arquivo/poses; só run_id/renders diferem). Reprodução em `tests/REPRODUCAO.md`.

## Limitações / HOLD
- Fitting NÃO aprovado; sinal assinado com erro medido nas amostras controladas; topologia do suéter com tris/ngons concentrados em ombro/cava/cotovelo; interseções em poses. Próximo passo sugerido: corrigir geometria/fluxo e normais do corpo antes de qualquer promoção — fora do escopo de medição deste ciclo.
- Segredos: nenhum; caminhos pessoais removidos de logs/código/imagens entregues. Nada apagado; canal Zora não usado.
