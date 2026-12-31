# MWBS Smart Cut — mapa de integração (CYCLE-0007, ordem B6.5.6)

Primeira entrega Smart Cut conforme a ordem: mapa de integração em nível de
fonte + testes de matemática pura de modelagem. **Nenhum piloto vivo no
Mixar foi executado** — B6.5.6 exige autorização após este mapa. Nenhum
addon novo, nenhum scanner paralelo, nenhuma segunda engine de extrusão,
nenhum runtime de roupa no Unity.

## Módulos existentes inspecionados (Brain, somente leitura, 2026-12-31)

Raiz: `BR_Brain/GARMENT_FORGE_BLENDER/GARMENT_FORGE_BLENDER/addon/`
(espelho em `blender_addon/garment_forge/` para vários módulos; o pacote
instalado `garment_forge` no Mixar é o dono da integração/registro —
inventariado no pre-flight `visao.py`: 26 addons, `garment_forge` e
`MBLab` presentes).

| Módulo | Papel real (fonte lida) | Limite declarado na fonte | Uso no Smart Cut |
|---|---|---|---|
| `body_analyzer.py` (V295, 35 linhas) | Amostrador BVH de seções do torso; amostras marcadas `SCAN_RAY_INFERRED`, Z-up/metros | Sem landmarks anatômicos reais; não é modelagem automática | Adapter: Smart Cut consome seções como *inferidas*, nunca como landmark medido (B6.2.1) |
| `connected_tshirt_builder.py` (V296, 145 linhas) | Protótipo de camiseta conectada única, 64 segmentos/29 linhas, T-pose | Índices fixos, sem intérprete de imagem 2D | Referência de topologia/branching do piloto camiseta; índices fixos removidos/adaptados antes de generalizar (B6.3) |
| `extrusion_garment_builder.py` (V295, 97 linhas) | Engine loops ordenados → superfície quad conectada | Não é intérprete de imagem nem gerador completo; loops devem vir validados | Destino dos loops-guia 3D aprovados (B6.2.8); recebe só loops validados |
| `fabric_drape_fit.py` (V297, 144 linhas) | Fitting fabric-first + staging Cloth | Exige garment/collider independentes; não garante não-penetração por triângulo | Só em estágio descartável rigged/collided após topologia passar (B6.2.9) |
| `collision_solver.py` (V295, 12 linhas) | Contador de pares de triângulos | Sem profundidade assinada, sem solver | Substituído na validação pelo pipeline BVH avaliado já usado nos ciclos 0002–0007 (distância assinada, classes de casca); módulo preservado, não apagado |
| `topology_validator.py` (V295, 46 linhas) | Componentes, vértices soltos, degenerados, boundary/non-manifold | — | Validação de topologia do piloto, aberturas intencionais nomeadas (B6.2.10) |
| `animated_cloth_and_connected_trims.py` (V298, 5821 B) | Trims conectados + Cloth animado | Assume topologia V296 de 1.952 vértices; self-collision desligado | Não aplicar a topologia arbitrária; cache novo independente se usado (B6.4) |
| `airframe_builder.py` (1584 B) | Curvas-guia/regiões do airframe | Guia de construção, nunca renderiza | Origem das linhas de construção sobre o filme (B3), sem virar geometria final |

## Pipeline Smart Cut (B6.2) × estado neste ciclo

1. Input/proveniência — descoberta read-only do filme em `metrics/`
   (`skin_film_guide_descoberta_readonly`); observado ≠ inferido.
2. Topologia de modelagem — **HOLD** (piloto não autorizado ainda).
3. Desenvolvimento 3D→2D — matemática pura entregue
   (`source/smart-cut/smart_cut_pattern_math.py::flattening_distortion`,
   gate HOLD se não-desenvolvível dentro do stretch do tecido).
4. Geometria de corte — `offset_polygon` (linha de costura → linha de
   corte) + `notch_positions` testados.
5. Tecido/grão — `grain_check` testado; perfil de tecido real **HOLD**
   (nenhum parâmetro inventado).
6. Engenharia de costura — `seam_pair_report` + `distribute_ease`
   testados; costura invertida/desigual é rejeitada, nunca forçada.
7. Marker/nesting — `marker_efficiency` testado com regra de rotação
   por grão.
8. Reconstrução 3D — destino é o V295 existente; **HOLD** até piloto.
9. Iteração fit/material — V297 em estágio descartável; **HOLD**.
10. Validação independente — pipeline BVH dos ciclos (assinado, casca,
    poses) já operacional e usado neste ciclo na seção C.
11. Saída — SVG/DXF + mesh + manifestos: **HOLD** até piloto aprovado.

## Testes

`tests/test_smart_cut_pattern_math.py` — 13/13 PASS (determinístico,
sem bpy): comprimento/área, resampling, par de costura (pass/ease-HOLD/
fail), distribuição de ease, distorção de flattening (plano PASS, curvo
HOLD), offset de margem de costura, notches, grão (incl. bias e direção),
marker efficiency + regra de rotação, determinismo.

## Gates para o piloto (B6.4) — o que falta, exato

- Autorização do Marcelo/ChatGPT para o piloto vivo descartável (B6.5.6).
- Proveniência/coordenadas do filme resolvidas (ver descoberta read-only
  nas métricas: se o filme não coincide com o corpo atual, ele não pode
  ser superfície de projeção sem análise de correspondência).
- Referências de imagem da camiseta piloto + landmarks com confiança.
- Perfil de tecido real (stretch, espessura, massa, grão).
- Registro runtime do pacote instalado conferido no Mixar vivo.
