# INTERNET 3D RECONSTRUCTION
Módulo independente de pesquisa multi-fonte e reconstrução geométrica própria para GARMENT_FORGE_BLENDER.

A internet é biblioteca de evidências, não fonte da malha final. O sistema pesquisa imagens, documentação e modelos 3D públicos, extrai descritores/medidas e constrói geometria nova por algoritmos próprios.

Pipeline: consulta -> pesquisa/licença/proveniência -> agrupamento de variantes -> análise multi-vista -> calibração/escala -> análise de referências 3D -> grafo de componentes -> reconstrução paramétrica -> wireframe/topologia própria -> QA -> Blender.

Estado: especificação e contratos iniciais criados. Busca automatizada, visão computacional, reconstrução e integração Blender ainda não implementadas nem validadas. Nenhum modelo foi baixado.
Leia docs/ALGORITHM_DESIGN.md e tests/TEST_PLAN.md.
