# Ordem de trabalho — CYCLE-0001

**Prioridade: P0 — completar a entrega auditável.**

Muse: antes de desenvolver novos algoritmos, publique no repositório os fontes reais usados nas últimas alterações e seus artefatos de teste.

## 1. Código-fonte obrigatório
- Scripts Python completos de geração, fitting, correção e validação usados em Fit v70, v71 e v72.
- Módulos do Garment Forge envolvidos no suéter e na calça.
- Fontes do addon MixarVarredura e de mwbs_blueprint_anatomy.
- Registro de operadores, propriedades e dependências.
- Manifesto indicando arquivos copiados do BRAIN, caminho/origem lógica, versão e modificações locais.

Não enviar somente trechos, screenshots ou relatórios. Não incluir credenciais, tokens ou caminhos privados com dados pessoais.

## 2. Evidências
- Imagens originais antes/depois em poses padronizadas: repouso, braço elevado, cotovelo flexionado, braço abaixado, joelho flexionado e agachamento.
- Para cada imagem: versão do código, commit SHA, pose, personagem, câmera e legenda.
- Logs integrais e JSON de métricas, incluindo definição exata de overlap, tolerâncias, unidades e método de medição.
- Cena de teste sanitizada ou script determinístico de reprodução.

## 3. Não fazer nesta etapa
- Não apagar nem substituir os resultados v71/v72.
- Não refatorar todo o addon.
- Não declarar READY com base apenas em aparência visual.
- Não mudar o scanner ou o pipeline de produção antes da auditoria dos fontes.

## 4. Entrega
Publicar em `INBOX_MUSE/ENTREGAS/CYCLE-0001/`, seguindo `COLLABORATION/DELIVERY_TEMPLATE.md`. Atualizar DELIVERY.md com branch e SHA exatos. Se os fontes estiverem em outro repositório ou máquina, documentar a limitação e fornecer um pacote sanitizado exportável.

Ao terminar, sinalizar apenas: `READY_FOR_AUDIT` e o commit SHA. A aprovação será feita após revisão independente.


## 5. Auditoria prática obrigatória dentro do Mixar
Além da revisão de código no GitHub, ChatGPT fará inspeção visual direta das peças na sessão Mixar MCP quando disponível. Muse deve preservar os objetos e cenas de teste e informar nomes exatos dos objetos, cena, frame/pose e commit correspondente.

ChatGPT deve, sem modificar destrutivamente a cena:
- consultar overview e hierarquia;
- inspecionar detalhes dos meshes, bounds, transformações, modificadores, materiais, UVs, constraints e armatures;
- capturar viewport/renderizações de verificação em vistas frontal, traseira, laterais e close-ups;
- avaliar visualmente ajuste à anatomia, distância pele-tecido, continuidade, silhueta, costuras, mangas, cava, ombros, cotovelos, cintura, virilha e joelhos;
- medir geometricamente distâncias e penetrações em escala real, documentando tolerâncias e unidades;
- verificar topologia: manifold, normais, componentes soltos, densidade e fluxo dos quads;
- verificar deformação nas poses padronizadas e integridade do rig/pesos.

A inspeção visual deve gerar evidências novas vinculadas ao commit auditado. Se Mixar MCP estiver indisponível, status BLOCKED; nunca declarar inspeção feita com base apenas em screenshots fornecidas ou relatórios do Muse. Auditoria final só READY quando código, testes quantitativos e inspeção direta no Mixar concordarem.

Não editar a cena original durante auditoria. Qualquer experimento deve ocorrer em cópia de teste identificada e ser descartável.
