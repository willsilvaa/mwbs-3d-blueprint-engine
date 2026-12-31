# MWBS 3D Blueprint Engine — Protocolo de colaboração Muse ↔ ChatGPT

Este diretório é o canal oficial de trabalho entre Muse e ChatGPT. A comunicação técnica deve acontecer por arquivos versionados neste repositório, sem depender de prompts copiados manualmente a cada ciclo.

## Fluxo obrigatório
1. Muse lê este protocolo e consulta `INBOX_MUSE/` antes de iniciar uma tarefa.
2. Muse registra cada entrega em `INBOX_MUSE/ENTREGAS/<ID>/`, incluindo código-fonte completo, imagens, logs, testes, métricas, versões e commit de origem. Não basta enviar screenshots ou relatórios.
3. ChatGPT audita a entrega comparando-a com o código anterior, BRAIN, addons existentes, critérios de aceitação e evidências.
4. ChatGPT publica parecer e correções em `OUTBOX_CHATGPT/`, com IDs de achados, severidade, arquivos/linhas, reprodução, correção proposta e testes obrigatórios.
5. Muse implementa as correções e publica nova entrega, referenciando o ID do parecer. O ciclo se repete até aprovação.
6. Somente mudanças aprovadas podem ser marcadas READY. HOLD significa que há pendências ou evidências insuficientes.

## Regras de integridade
- Não sobrescrever nem remover funcionalidades existentes sem autorização e plano de migração.
- Preservar o BRAIN como fonte de referência e registrar de onde cada código foi copiado.
- Nunca declarar que código foi instalado, executado ou validado se isso não aconteceu.
- Separar resultados medidos de hipóteses e inspeção visual.
- Toda alteração deve incluir testes automatizados ou passos reproduzíveis de validação no Blender/Mixar.
- Nunca incluir tokens, senhas, chaves API, dados privados ou arquivos pessoais.
- Não fazer push direto de experimentos incompletos sobre a branch principal. Preferir branches e PRs; quando isso não for possível, usar commits pequenos e identificáveis.
- Manter imagens originais e resultados antes/depois, sem substituir evidências anteriores.

## Pastas
- `INBOX_MUSE/`: entregas, código, evidências e respostas do Muse.
- `OUTBOX_CHATGPT/`: auditorias, ordens de correção e especificações técnicas do ChatGPT.
- `AUDIT_LOG/`: histórico cronológico dos ciclos e decisões.
- `COLLABORATION/`: protocolo, modelos e critérios.

## Status padronizados
- `RECEIVED`: arquivos recebidos, ainda não auditados.
- `AUDITING`: auditoria em andamento.
- `HOLD`: não aprovado; correções/evidências pendentes.
- `READY_FOR_RETEST`: correções entregues, aguardando reteste independente.
- `READY`: critérios técnicos aprovados.
- `BLOCKED`: dependência externa impede avançar.

## Identificação de cada ciclo
Usar IDs sequenciais como `CYCLE-0001`, `CYCLE-0002`. Cada entrega deve declarar o ciclo e o ID da ordem de correção atendida.
