# Scanner de proximidade anatômica — CYCLE-0003 (definições v2)
Módulo separado e não destrutivo; complementa o MixarVarredura, só mede.
Correções da auditoria CYCLE-0002 (itens 3–8): espessura+offset lidos do
modifier Solidify do objeto medido na mesma cópia (teste falha se o JSON
divergir); distância não assinada separada do sinal, sinal UNKNOWN perto
de bordas/tangente/divergência de ray parity; loops por coordenadas
normalizadas (bbox/altura) + landmarks do rig, matching um-para-um,
ambíguo = UNKNOWN/REVIEW_REQUIRED; topologia quads/tris/ngons separados;
poses avaliadas em cópia com shape keys dirigidas + armature.
