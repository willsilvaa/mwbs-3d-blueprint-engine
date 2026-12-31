# Blueprint Anatomy Engine v1 — MB-Lab + Blueprint Engine (05/11/2026)

## Missão aprovada
Reutilizar o MB-Lab instalado no Mixar/Blender 5.2 como motor anatômico, com o Blueprint Engine como planejador e validador geométrico. Não reconstruir do zero a anatomia já parametrizada. Prioridade: referências verificáveis, malha original preservada, refinamentos coerentes, QA e exportação bloqueada até aprovação.

## Estado verificado
- Mixar conectado, bpy.app.version=(5,2,0).
- Add-on MBLab habilitado em bpy.context.preferences.addons, com bpy.context.scene.mblab_template_name (human_female_base), mblab_character_name (f_af01), mblab_body_mass e mblab_body_tone (ambos [0,1]).
- Cena MWBS_SCOPE_4X_MASTER não contém malha humana; não é possível declarar ajuste de um personagem real aprovado nesta cena.
- Arquivos novos na pasta BLUEPRINT_ENGINE:
  1. anatomy_engine.py: valida metas e referências, computa desvios com tolerância métrica; otimização determinística de parâmetros baseada em avaliador de malha; gera plano com etapas, SHA-256 e HOLD permanente.
  2. mblab_adapter.py: detecta MB-Lab, lê controles e malha selecionada, vértices/arestas/faces e fingerprint topológica, dimensões reais e landmarks EXPLÍCITOS por índice; sem alterações de geometria.
  3. blender_panel.py: inclui MWBS_BP_OT_anatomy_audit e MWBS_BP_PT_anatomy na lista de registro existente. São controles de diagnóstico SOMENTE LEITURA.
  4. tests/test_anatomy_engine.py: testes de plano, bloqueios, precisão, optimizer, entradas maliciosas/não finitas, fingerprints, landmarks, painel e sintaxe.
  5. package.json: somente runner dos testes Python via npm test; não instala dependências.
- Validação mais recente: 29/29 testes Python PASS (unittest via Windows PC Bridge, 05/11/2026). Além disso, criação de um personagem MB-Lab real, auditoria no painel e fitting de parâmetros RNA reais validados em staging. Não equivale a QA de aparência final do personagem.
- O painel de pré-construção original e a seção **Blueprint Anatomy | MB-Lab** estão VISÍVEIS no Mixar e a auditoria de leitura foi acionada com sucesso. O add-on auxiliar habilitado é AppData/Roaming/Mixar/Mixar/5.2/scripts/addons/mwbs_blueprint_anatomy.py, que reutiliza as classes, módulos e lógica desta pasta, sem duplicar a engine. Preferências do Blender salvas. Cena de staging salva em projects/MWBS_BLUEPRINT_ANATOMY_STAGING.mixar, com um único .mixar1 como backup.

## Fluxo obrigatório
1. **Referências**: frente/lado/costas, outras vistas 3/4, escala real e identificadores SHA-256. Uma imagem única não comprova volumes ocultos.
2. **MB-Lab**: escolher template correto e modelo-base; registrar versão, parâmetros originais, nome do objeto, rig, UV e shape keys. Trabalhar em staging reversível e manter no máximo um backup.
3. **Snapshot**: selecionar a malha MB-Lab; usar adaptador somente leitura. Confirmar proveniência pela informação do modelo, nunca presumir que toda malha selecionada foi criada por MB-Lab.
4. **Landmarks**: mapear índices topológicos do modelo (ombros, punhos, crânio, quadril, joelhos, tornozelos etc). Não inferir landmarks automaticamente por bbox. Medir distâncias e razões sem inventar dados.
5. **Anatomy Fit**: formular metas com valor em metros, tolerância e peso. fit_morph_parameters apenas recomenda configurações; avaliador pode fazer simulações em staging. O algoritmo não altera a fonte e não é garantia de semelhança visual.
6. **Ajustes reais MB-Lab**: habilitar só depois de validar o comportamento dos callbacks do MB-Lab instalado, isolação de personagem e rollback. Nunca aplicar no mestre por inferência da UI.
7. **QA**: comparar multivistas equivalentes, volumes anatômicos, simetria, regiões de juntas, contato com chão, malha manifold, rig em pelo menos três poses, rosto, cabelo e roupas quando aplicável; armazenar evidências. Critério 95% somente com métrica comprovada.
8. **Governança**: requer revisão humana, QA independente, V139/V111/V141 e documentação. A otimização métrica não substitui esses gates.

## Gates
- anatomy_engine.create_plan sempre export_gate=HOLD e production_gate=HOLD.
- Mesmo com tolerância métrica atendida: visual_qa=NOT_TESTED; production_gate=HOLD.
- Auditoria do painel NÃO cria personagens, não executa operadores MB-Lab e não modifica a cena.
- O ajuste morfológico real de massa/tônus por RNA MB-Lab está LIGADO SOMENTE EM STAGING. mblab_live_fit.py exige cena MWBS_BLUEPRINT_ANATOMY_STAGING, uma única malha MB-Lab comprovada, alvos numéricos válidos, rollback de parâmetros nas falhas; o botão da UI foi acionado e retornou QA numérico PASS. Referências usadas no smoke test são artificiais/não calibradas; produção e Unity continuam HOLD.

## Execução dos testes
Na pasta BLUEPRINT_ENGINE: `npm test`. O script invoca `py -3 -m unittest discover -s tests -p test_*.py`. Nenhuma dependência npm, nenhum download, nenhum crédito pago.

## Observação sobre regras persistentes do Mixar
A tentativa de salvar uma nova regra específica de Anatomy no armazenamento de regras do Mixar retornou: 'Rules could not be saved — store may be full or unavailable'. A orientação técnica fica persistida neste arquivo BR_Brain, não afirmar que a nova regra Mixar foi salva. As regras anteriores do Mixar permanecem em vigor.

## Compatibilidade e fontes técnicas
- Docs MB-Lab (modelagem por mass/tone/age e Auto-Modeling/Measures): https://mb-lab-docs.readthedocs.io/en/latest/creation_tools.html
- Repositório oficial MB-Lab 1.8.1 (desenvolvimento original migrou para Charmorph): https://github.com/animate1978/MB-Lab
- Não migrar, instalar nem atualizar a versão em produção automaticamente: usar o add-on MBLab já instalado.

## Aceitação executada e próximos gates
Staging real criada e salva, modelo MB-Lab f_af01 com 18.210 vértices, 17.288 faces, 71 pose bones, cinco mapas UV, 70 grupos de vértices. O fitting RNA real foi confirmado com metas em centímetros oriundas de teste (não de imagem calibrada), erros abaixo de 3 mm e reversibilidade testada. Auditoria multivista gerou oito capturas no Brain; 3 poses amostradas e restauradas. A malha base apresenta 1.554 arestas de fronteira e requer revisão das regiões abertas, embora não contenha faces degeneradas na checagem. Referência anime com vistas múltiplas está disponível em BR_Brain/CHARACTER_SCAN/VID_20261103_221429, mas altura 1,72 m é assumida e câmera não calibrada. Não atribuir fidelidade ou 95% sem métricas visuais comparáveis. Texturas iris_color.png e iris_bump.png corrigidas da instalação antiga 4.1 para 5.2 e carregadas. O próximo gate de produção exige escala e landmarks da referência, retarget de forma/estilo, vistoria topológica, QA visual e testes completos de materiais/rig; **exportação sempre HOLD até aprovação**.
