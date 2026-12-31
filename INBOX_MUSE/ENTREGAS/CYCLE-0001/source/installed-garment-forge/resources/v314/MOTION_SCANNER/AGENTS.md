# Instruções para agentes — MOTION SCANNER

Leia README.md e docs/IMPLEMENTATION_PLAN.md antes de alterar código.
Preserve Scanner Facial, Body Scanner e Garment Forge.
Não trate estimativas monoculares como geometria métrica observada.
Classifique dados como OBSERVED, INFERRED, USER_PARAMETER ou DEFAULT.
Mantenha timestamps originais, confiança e estados de oclusão.
Nunca interpole lacunas indefinidamente nem esconda perda de tracking.
Trabalhe em cópias do personagem e do .blend; não altere rig/weights originais.
Não declare Blender/Unity validado sem evidências em tests/TEST_REPORT.md.
Não baixar modelos sem verificar fonte, licença, versão e SHA-256.
