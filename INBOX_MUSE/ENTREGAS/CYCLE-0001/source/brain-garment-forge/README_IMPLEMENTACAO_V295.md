# GARMENT FORGE — COMPLEMENTO V295: EXTRUSÃO PROCEDURAL
Data: 2026-11-02. Origem: arquivo fornecido pelo proprietário.

## Estrutura preservada
- `addon/ALGORITMO_EXTRUSAO_PROCEDURAL.md` — especificação ORIGINAL exata, SHA256 71f878172f4d1d4b42753e6cc748f22f9d681e6349e08cdcf11706d5f0d3d67a, 29.826 bytes.
- `addon/extrusion_garment_builder.py` — constrói UM objeto com loops ordenados; quads entre cada par de loops, BMesh e abertura intencional em extremidades.
- `addon/body_analyzer.py` — amostra seções por BVH da malha scanner; retorna origem do dado SCAN_RAY_INFERRED, **sem landmarks**.
- `addon/airframe_builder.py` — contrato preliminar de Airframe e provenance.
- `addon/topology_validator.py` — conectividade, loose vertices, degeneração, bordas abertas e non-manifold.
- `addon/collision_solver.py` — pares de triângulos em interseção; **não mede profundidade assinada de penetração**.
- `addon/__init__.py` — API experimental.
- `blender_addon/garment_forge/extrusion_garment_builder.py` — fonte do núcleo replicada no pacote efetivamente instalável existente, **sem alterar o __init__.py ou registro dos operadores ativos**. O add-on scanner existente continua funcionando. Recarregar/completar registro futuramente apenas depois de passar QA.

## Teste que realmente foi executado no Mixar / Blender
Arquivo: `BR_Brain/MIXAR_3D_PIPELINE/MWBS_V295_PRE_LOOP_EXTRUSION_SAFETY.blend` (backup ANTES).
Na cena de trabalho em pose T, amostras corporais retiradas do wireframe V292 por raios horizontais: 13 loops x 40 amostras, z=0.953–1.120m e folga radial nominal 24mm.
Núcleo BMesh equivalente ao módulo de extrusão executado via MCP Mixar (não executamos dinamicamente os arquivos .py do disco, pois o sandbox da ponte proíbe importação dinâmica): `MWBS_V295_LOOP_EXTRUSION_TEST`, 520 vértices, 480 quads, 1 só componente conectado, zero faces degeneradas, zero vértices soltos; 80 arestas abertas intencionais = gola e barra do tubo teste; 0 pares de triângulos sobrepostos ao corpo escaneado; distância geométrica mínima medida ~11.838mm, máxima ~23.999mm.
Esse teste prova o PRINCÍPIO de extrusão de loops contínuos em região do tronco; NÃO é camiseta pronta, nem testou mangas conectadas, collar, imagem 2D, autorig, pose dinâmica ou o operador Python como módulo end-to-end.
O protótipo está OCULTO na cena, evitando interferir no V294 colete já validado.

## Regra de construção daqui em diante
Para uma roupa com continuidade topológica:
1. Scanner/body analyzer: scan existente T, landmarks reais/inferidos rotulados.
2. Reference analyzer: solicitar ou usar imagem real fornecida; não inventar desenho faltante.
3. Airframe: loops ordenados e aberturas planejadas (gola, cavas, mangas e bainha), metadados de origem/folga.
4. Extrusion garment builder: extrudar contorno por contorno em UMA malha de saída; para manga reservar abertura real e extrudar sua borda, SEM criar cilindros independentes sobrepostos.
5. Validação de topologia (malha conectada; quad areas; bordas permitidas), colisão BVH + folgas, espessura só depois da malha-base aprovada.
6. Transferência de peso e testes de braço/cotovelo/marcha; métricas + captura 8 vistas; export Unity apenas após autorização/lease V121.
7. Guardar versões staged; preservar originais do scanner, personagem, arma, roupas V293/V294, NLA e cenas Unity.

## PENDÊNCIAS DA ESPECIFICAÇÃO 1.0
- `reference_analyzer`: image segmentation, 2D landmarks, transformações.
- `airframe_builder`: seções anatômicas reais, ramificações e costuras; versão atual só contrato do torso.
- `body_analyzer`: eixos locais arbitrários e medição antropométrica confiável; versão atual exige T e Z-up explícitos.
- `extrusion_garment_builder`: mangas conectadas, gola, decote e tratamento múltiplos diâmetros de loop.
- `collision_solver`: profundidade assinada, correção iterativa, auto-colisão e múltiplas poses.
- `rig_adapter` e `test_runner` são ARQUITETURA PLANEJADA, ainda não implementada neste complemento.
- Interface/registro do novo operador na UI Blender e reinstalação/ativação da versão atualizada (não perturbar usuário).
- Teste integrado end-to-end do arquivo .py em runtime Blender normal, não confirmado. Teste geométrico equivalente no Mixar PASS.

Estado geral: DOCUMENTO INTEGRADO E HASH VALIDADO; NÚCLEO CRIADO E TESTE GEOMÉTRICO EQUIVALENTE PASS; PIPELINE COMPLETO / ADD-ON ATIVO V295 HOLD.
