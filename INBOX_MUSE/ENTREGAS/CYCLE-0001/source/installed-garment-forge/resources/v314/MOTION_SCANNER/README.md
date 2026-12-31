# MOTION SCANNER — captura de movimento por vídeo

Módulo independente do GARMENT FORGE BLENDER para extrair movimento corporal de vídeos de câmera fixa e transferi-lo a um armature do Blender.

**Estado:** planejamento técnico v1. Arquitetura definida; implementação e validação no Blender do PC ainda não executadas. Não declarar produção até concluir os gates em docs/IMPLEMENTATION_PLAN.md e gerar tests/TEST_REPORT.md.

Entrada: vídeo local MP4/MOV, timestamps, FPS, resolução, calibração opcional e armature-alvo.
Saída: poses temporais com confiança, esqueleto estimado, Action do Blender, relatório QA e FBX opcional.

Execução local por padrão. Modelos devem ter licença, versão e SHA-256 registrados. Nenhum vídeo precisa ser enviado à nuvem.

Fluxo: ingestão → detecção de pessoa → pose 2D/2.5D → tracking temporal → reconstrução 3D estimada → retarget → Action Blender → QA/exportação.

O Motion Scanner não altera nem substitui Scanner Facial, Body Scanner ou Garment Forge. O Body Scanner fornece o rig/perfil do personagem-alvo quando validado; Motion Scanner produz animação. Leia docs/IMPLEMENTATION_PLAN.md e schemas/motion_take.schema.json antes de implementar.
