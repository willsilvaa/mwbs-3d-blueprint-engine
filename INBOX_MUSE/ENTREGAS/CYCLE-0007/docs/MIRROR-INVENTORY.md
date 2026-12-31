# Espelho Brain/Unity na workstation Muse — inventário (CYCLE-0007, ordem F)

Ordem F.1: inventariar antes de sincronizar e reportar. **Nenhuma
sincronização foi feita neste ciclo.**

## Resultado do inventário (2026-12-31)

- Workstation Muse (esta VM): **não existe cópia local de `BR_Brain`
  nem do projeto Unity** em `~/workspace` (busca por `BR_Brain`,
  `ProjectSettings`, `TheForest` até profundidade 3: nenhum resultado;
  `~/workspace/ecossistema/` contém apenas `agency-agents`).
- Portanto não há raízes locais, remotes, branches, commits, versão
  Unity, caminho de addon instalado nem registro Blender/Mixar locais
  para reportar — a premissa da ordem ("a workstation já tem suas cópias")
  não se verifica nesta máquina. Estado: **HOLD**.
- Fonte canônica acessada neste ciclo: Brain no PC via Bridge
  (`brain_session`, somente leitura, índice de 65.336 entradas, raiz
  `REA-GAME/TheForest_Unity6_MCP` no PC) e GitHub
  `willsilvaa/mwbs-3d-blueprint-engine` como central de instruções/
  entregas aprovadas.
- Addon `garment_forge` instalado e registrado é no Mixar do PC
  (pre-flight: 26 addons inventariados), não nesta workstation.

## O que falta para fechar F (exato)

1. Decisão do Marcelo: criar o espelho completo nesta workstation
   (cópia integral de `BR_Brain` + projeto Unity com `Assets`,
   `Packages`, `ProjectSettings`, `.meta`/GUIDs) ou declarar o PC como
   única cópia de trabalho e o GitHub como espelho de instruções.
2. Se criar: transferência com manifesto (caminho relativo, tamanho,
   SHA-256), backup datado, comparação nos dois sentidos, sem flags de
   mirror que apaguem arquivos só-destino, e recibo de aceitação
   (F.8) — volume e rota precisam de gate próprio; nada foi copiado
   às cegas neste ciclo.
3. Verificação de abertura do Unity + Console só é possível onde o
   Unity existe (PC); nesta workstation não há Unity instalado
   verificado.
