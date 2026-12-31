# Gate D — Brain/Unity mirror resolution: HOLD (identidade resolvida, decisão do dono pendente)

## Máquinas identificadas (verificado, não presumido)
1. **Workstation do Optimus (esta execução)**: VM Linux `htch-runtime`
   (kernel 7.0.0-58-generic x86_64), Python 3.12.3, workspace `~/workspace`
   (9,6 GB, disco 150 GB/144 GB livres). Busca em `~/workspace`:
   **nenhum** `BR_Brain`, `ProjectSettings`, `TheForest*` ou `*.unity`;
   `~/workspace/ecossistema/` só `agency-agents`. Não há cópia local
   Brain/Unity nesta VM, nem Unity instalado verificado.
2. **PC Windows do Marcelo** (via MWBS-PC-Bridge, win32, Bridge v0.3.1):
   raiz canônica `C:\Users\willsilva\REA-GAME\TheForest_Unity6_MCP`
   com `BR_Brain/`, `Assets/`, `Packages/`, `ProjectSettings/`, `Tools/`,
   `.agents/` (listagem via Bridge). `brain_session` somente leitura:
   índice vivo 65.336 entradas/26 categorias sobre essa raiz.
   Mixar 4.5.15 + addons (garment_forge, MBLab etc.) instalados **no PC**.
3. GitHub `willsilvaa/mwbs-3d-blueprint-engine`: canal de ordens/entregas/
   auditoria, não substituto do projeto Unity.

A divergência está resolvida: as cópias existem **no PC do Marcelo**; a VM do
Optimus acessa via Bridge/Brain somente leitura e nunca teve espelho local.
Nenhum dos relatórios estava errado — eram máquinas diferentes.

## Decisão necessária (HOLD)
Gate D PASS exige manifestos reconciliados + integridade Unity/addon, o que
só fecha com decisão explícita do Marcelo:
(a) declarar PC como cópia canônica única + GitHub como canal (sem espelho
na VM) — fecha a divergência sem transferência; ou
(b) autorizar espelho completo na VM (Assets/Packages/ProjectSettings/.meta,
excluindo Library/Temp/Logs regeneráveis) com manifesto SHA-256, backup
datado, comparação dois sentidos, sem flags destrutivas — volume/rota com
gate próprio. **Nenhuma sincronização/transferência foi feita.**
