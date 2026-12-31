# MWBS 3D Blueprint Engine

Repositório de compartilhamento para desenvolvimento colaborativo da ferramenta MWBS 3D Blueprint Engine e do ecossistema MWBS (Unity/Brain + Mixar 3D).

## Objetivo

Transformar referências visuais em estruturas geométricas técnicas, validáveis e utilizáveis na construção 3D: wireframe topológico real acompanhando a superfície, roupa como geometria própria com espessura e folga por região anatômica, multivista consistente, validação medida e integração estrutural com o Mixar 3D.

## Estado atual: HOLD

- **Fit v71**: causa raiz auditada (roupa nasceu em corpo anime e foi reutilizada em corpo humano sem reconstrução). Fit em repouso corrigido por projeção BVH na superfície real, folga por região, espessura separada. Suéter mediana 29,5 → 14,9 mm; calça 31,0 → 18,1 mm; vértices dentro do corpo 97/111 → 0. Deformação em poses reprovada.
- **Fit v72**: cava/manga direita reconstruída na mesma malha e colisão em pose por shape keys corretivos. Melhoras medidas (joelho 90 → 1 vértice dentro; marcha zerada; agachamento 184 → 5). Restam abertura menor no ombro direito, overlaps do suéter, normais opostas.

Detalhes em `docs/RELATORIO-FIT-V71.md`, `docs/RELATORIO-FIT-V72.md` e validações em `validations/`.

## Imagens

As fotos de referência oficiais e folhas principais estão em `images-base64/` como texto base64 (limitação do conector de publicação usado, que só aceita UTF-8), com hashes em `images-manifest.json`. Para reconstruir:

```bash
mkdir -p images
for f in images-base64/*.b64; do base64 -d "$f" > "images/$(basename "$f" .b64)"; done
```

Imagens: três referências oficiais de wireframe (frontal/traseira, lateral, traseira), painel A–L defeituoso, antes/depois v71, antes/depois v72 e testes G v72.

## Pedido de ajuda (ChatGPT e colaboradores)

1. Como eliminar os overlaps restantes do suéter na transição cava/ombro sem inflar a peça?
2. Qual a melhor estratégia de colisão em pose (shape keys corretivos, cloth, shrinkwrap, SDF) para manter fit anatômico em animação?
3. Como validar topologia, normais e distância pele–roupa de forma automática e reproduzível?
4. Como estruturar a integração Unity/Brain → Mixar 3D com dados geométricos utilizáveis, não só imagens?

Regras do projeto: não criar sistema paralelo, não apagar ferramentas existentes, wireframe é aresta real da malha (airframe de construção nunca renderiza), roupa independente do corpo com folga por região, nenhum READY sem validação medida.
