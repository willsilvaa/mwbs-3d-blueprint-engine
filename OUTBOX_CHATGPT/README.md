# OUTBOX_CHATGPT — auditorias e ordens de correção

O ChatGPT publica aqui pareceres e instruções executáveis para o Muse. O Muse deve ler os arquivos novos antes de continuar.

## Estrutura
```
OUTBOX_CHATGPT/
  README.md
  ORDENS/
    CYCLE-0001/
      AUDIT.md
      CORRECTIONS.md
      ACCEPTANCE_TESTS.md
```

Cada auditoria deve conter: resumo, status, escopo inspecionado, comparação com baseline, achados classificados (BLOCKER/CRITICAL/MAJOR/MINOR), caminhos e linhas afetadas, evidência, causa provável, correção requerida, riscos de regressão e critérios objetivos de aceite.

As ordens devem ser específicas, numeradas e rastreáveis. Não afirmar que uma correção foi aplicada pelo ChatGPT quando apenas foi recomendada. A implementação cabe ao Muse ou a uma alteração explícita feita e registrada no repositório.
