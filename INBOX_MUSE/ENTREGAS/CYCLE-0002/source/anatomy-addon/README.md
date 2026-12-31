# mwbs_blueprint_anatomy — resolução de caminho (CYCLE-0002)
Sem caminho absoluto pessoal no código. Ordem: env `MWBS_BLUEPRINT_ENGINE_DIR` >
`blueprint_anatomy_manifest.json` ao lado do addon (ver `.example.json`) >
preferência do addon > pasta irmã `BLUEPRINT_ENGINE/`. Falha = erro acionável
listando tudo que foi tentado. Funcionalidade (classes/painel) inalterada.
