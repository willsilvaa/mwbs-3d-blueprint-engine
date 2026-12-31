# GARMENT_FORGE_BLENDER
## Especificação algorítmica — construção procedural de roupas por extrusão guiada

**Versão:** 1.0  
**Objetivo:** definir o algoritmo para transformar um scan corporal 3D, uma imagem frontal 2D de referência e o Airframe/Wireframe da peça em uma malha de roupa contínua, construída proceduralmente por crescimento de contornos e extrusões no Blender.

> Este documento é uma especificação de implementação. Ele não afirma que o algoritmo já foi integrado ou validado no Blender. A implementação deve ser feita no projeto existente, preservando o scanner, os módulos e os arquivos atuais.

---

## 1. Objetivo funcional

A ferramenta deve receber três entradas:

1. **Body Scan:** malha 3D do personagem, com escala, orientação e transformações conhecidas.
2. **Imagem de referência:** imagem 2D, normalmente frontal, que descreve a aparência e o desenho da roupa.
3. **Body/Airframe:** dados geométricos produzidos pelo scanner, contendo regiões anatômicas, landmarks, contornos, eixos, medidas e superfícies de encaixe.

A saída é uma peça de roupa:

- construída por algoritmo, sem modelagem manual;
- formada por uma malha coerente e conectada sempre que a topologia da peça permitir;
- ajustada à anatomia do personagem;
- com folga configurável entre tecido e corpo;
- com espessura, normais e topologia verificadas;
- preparada para receber pesos do rig e ser testada em poses;
- acompanhada de relatório de validação.

O mecanismo principal de construção é o **crescimento procedural da malha por extrusão de contornos**. O algoritmo não deve criar dezenas de objetos independentes e tentar uni-los no final como estratégia padrão.

---

## 2. Princípio arquitetural

Separar o sistema em quatro responsabilidades:

| Módulo | Responsabilidade |
|---|---|
| `body_analyzer` | Interpretar o scan, escala, anatomia, landmarks e superfícies corporais. |
| `reference_analyzer` | Interpretar a imagem 2D, silhueta, linhas, cores, recortes e proporções visíveis. |
| `airframe_builder` | Combinar anatomia e referência para produzir curvas-guia e regiões de construção da roupa. |
| `extrusion_garment_builder` | Construir a superfície da roupa por loops, extrusões, ramificações e operações BMesh. |

Módulos auxiliares:

- `collision_solver`: mede e corrige interseções com o corpo.
- `topology_validator`: verifica conectividade, faces degeneradas, normais e bordas abertas.
- `garment_fitter`: controla folga, simetria e adaptação anatômica.
- `rig_adapter`: transfere ou calcula pesos para o esqueleto.
- `test_runner`: executa testes automáticos e gera relatório.

O scanner não deve ser confundido com o construtor de malha. Ele fornece a descrição geométrica do corpo e ajuda a interpretar a referência. O construtor procedural usa esses dados para produzir a roupa.

---

## 3. Limitações da imagem 2D

Uma imagem frontal não contém informação suficiente para determinar unicamente as costas, a profundidade, a espessura do tecido ou a construção interna da peça.

Portanto, o algoritmo deve separar:

### 3.1 Informação observável

Pode ser extraída ou estimada da imagem:

- silhueta frontal;
- posição relativa de gola, ombros, mangas, cintura e barra;
- linhas de costura visíveis;
- recortes e estampas;
- proporção entre partes visíveis;
- cores e materiais aparentes.

### 3.2 Informação inferida

Precisa ser reconstruída com base no corpo escaneado e em regras configuráveis:

- profundidade da peça;
- contorno das costas;
- perfil lateral;
- curvatura ao redor do tronco;
- parte posterior das mangas;
- folga e espessura;
- costuras que não aparecem na imagem.

A ferramenta deve marcar os dados inferidos como estimativas. Não deve apresentar as costas reconstruídas como se tivessem sido observadas na referência.

### 3.3 Estratégia padrão para a parte oculta

1. Usar o scan como limite anatômico tridimensional.
2. Usar simetria bilateral quando a peça aparentar ser simétrica.
3. Usar seções transversais do corpo para reconstruir profundidade.
4. Usar parâmetros de folga e proporções da parte frontal.
5. Gerar uma superfície posterior suave e editável.
6. Permitir que o usuário forneça uma segunda imagem posteriormente, sem exigir isso para o protótipo inicial.

---

## 4. Sistema de coordenadas e normalização

Antes de gerar qualquer geometria, normalizar os dados.

Definir:

- `U`: eixo horizontal do personagem;
- `V`: eixo vertical, da base dos pés ao topo da cabeça;
- `W`: eixo de profundidade, da frente para trás;
- `origin`: origem anatômica definida pelo scanner;
- `scale`: fator de unidade do projeto.

No Blender, não presumir que o personagem esteja alinhado aos eixos globais. Criar uma transformação entre o espaço local do corpo e o espaço de trabalho da ferramenta.

Se `p_world` é um ponto no mundo e `M_body` é a matriz do corpo:

```python
p_local = M_body.inverted() @ p_world
```

Aplicar ou contabilizar escala antes de medir distâncias. Evitar misturar centímetros, metros e unidades arbitrárias.

### 4.1 Validações iniciais

- objeto do corpo existe e é uma malha;
- escala não é zero;
- transformações são conhecidas;
- malha possui faces;
- bounding box tem dimensões plausíveis;
- eixo vertical e frente do personagem foram identificados;
- personagem não está invertido ou rotacionado de forma inesperada.

Se alguma validação falhar, interromper a geração e emitir erro compreensível.

---

## 5. Dados corporais necessários

O `body_analyzer` deve produzir um `BodyProfile` estruturado. Não depender somente de nomes de vértices ou de índices fixos, pois eles mudam quando a topologia do scan muda.

Estrutura conceitual:

```json
{
  "schema_version": "1.0",
  "body_object": "BodyScan",
  "units": "meters",
  "coordinate_frame": "body_local",
  "front_direction": [0, 0, 1],
  "up_direction": [0, 1, 0],
  "landmarks": {
    "neck_center": [0, 0, 0],
    "left_shoulder": [0, 0, 0],
    "right_shoulder": [0, 0, 0],
    "chest_center": [0, 0, 0],
    "waist_center": [0, 0, 0],
    "hip_center": [0, 0, 0]
  },
  "regions": {},
  "cross_sections": {},
  "quality": {}
}
```

As coordenadas acima são apenas campos ilustrativos, não medidas reais.

### 5.1 Landmarks

Para uma camiseta, tentar obter:

- centro do pescoço;
- base do pescoço;
- ombro esquerdo e direito;
- axilas;
- centro do peito;
- linha inferior do peito;
- cintura;
- quadril;
- cotovelos, quando disponíveis;
- punhos, quando necessários.

Os landmarks podem vir de:

1. marcadores do scanner;
2. armature e pose/rest bones;
3. estimativa geométrica por seções e simetria;
4. intervenção manual mínima, somente quando a confiança for insuficiente.

Cada landmark deve possuir posição e confiança. O algoritmo não deve tratar uma estimativa incerta como medida exata.

### 5.2 Seções transversais

Em alturas `v_i`, intersectar o corpo com planos aproximadamente horizontais e obter contornos fechados.

Para cada seção, armazenar:

- altura;
- centro;
- largura;
- profundidade;
- contorno amostrado;
- normal local;
- qualidade da seção.

As seções permitem reconstruir a parte posterior e lateral mesmo quando a imagem só mostra a frente.

---

## 6. Interpretação da imagem de referência

O `reference_analyzer` deve produzir uma representação geométrica 2D, não uma malha 3D pronta.

### 6.1 Preparação

1. carregar a imagem;
2. preservar proporção original;
3. detectar ou permitir indicar a silhueta da peça;
4. separar, quando possível, roupa e fundo;
5. identificar eixo central;
6. estimar pontos-chave;
7. armazenar a confiança de cada detecção.

Se a segmentação automática não for confiável, solicitar uma máscara ou contorno simplificado. Não inventar limites ocultos.

### 6.2 Mapeamento 2D para o corpo

A imagem frontal deve ser alinhada ao plano frontal do personagem.

Usar landmarks correspondentes, por exemplo:

- centro da gola ↔ base do pescoço;
- extremos dos ombros ↔ landmarks dos ombros;
- axilas ↔ landmarks das axilas;
- centro da barra ↔ altura definida para a peça.

Com pelo menos três correspondências não colineares, calcular uma transformação 2D apropriada. Preferir transformação afim quando a referência não tiver perspectiva acentuada. Se houver perspectiva ou pose oblíqua, registrar a limitação e evitar deformar a imagem de forma arbitrária.

A transformação pode ser representada por:

`q = A p + t`

onde `p` é um ponto na imagem, `q` é sua posição no plano frontal do corpo, `A` é a matriz de transformação e `t` é a translação.

Usar mais pontos que o mínimo quando disponíveis e minimizar o erro por mínimos quadrados ponderados pela confiança.

### 6.3 Silhueta e contornos

Extrair contornos da máscara da peça e simplificá-los preservando cantos importantes.

Não usar apenas um contorno externo para todas as peças. Uma camiseta exige regiões de tronco, gola e mangas, com limites e junções coerentes.

---

## 7. Construção do Airframe

O Airframe é a estrutura intermediária entre a análise e a malha final. Ele deve conter:

- curvas-guia;
- loops de seção;
- limites da peça;
- zonas de ramificação;
- direção de crescimento;
- folga desejada;
- identificação das regiões;
- pontos de costura ou junção;
- origem de cada dado: referência, scan ou inferência.

Para uma camiseta, o Airframe deve representar pelo menos:

1. abertura da gola;
2. contorno do tronco;
3. abertura do pescoço;
4. ombros;
5. zonas de axila;
6. mangas;
7. barra inferior.

O Airframe não é apenas uma cópia do corpo. Ele representa o volume e o desenho pretendidos da roupa.

---

## 8. Modelo geométrico da folga

A roupa não deve coincidir com a pele. Definir uma folga `d` configurável.

Uma primeira aproximação é deslocar a superfície do corpo ao longo da normal:

`p_garment = p_body + d * n_body`

onde:

- `p_body` é um ponto da superfície corporal;
- `n_body` é a normal externa;
- `d` é a folga desejada.

Essa aproximação não é suficiente em regiões de alta curvatura, axilas, entrepernas ou superfícies próximas. Nesses locais, usar distância assinada ou consulta espacial e validar a menor distância real.

A folga pode variar por região:

```python
ease = {
    "torso": 0.012,
    "shoulder": 0.008,
    "sleeve": 0.010,
    "collar": 0.006
}
```

Os valores são exemplos em metros, não presets universais. Devem ser ajustados ao tipo de tecido, escala e objetivo visual.

A folga deve ser armazenada como parâmetro do projeto, não embutida de forma irreversível na geometria.

---

## 9. Algoritmo principal: crescimento por extrusão

### 9.1 Ideia

Em vez de gerar painéis independentes e tentar uni-los no final, construir a malha a partir de loops ordenados. Cada loop define uma seção do tecido. O algoritmo cria a próxima seção e conecta os vértices correspondentes, formando faces entre os loops.

Isso é a versão procedural e controlada do fluxo de extrusão usado na modelagem do Blender.

### 9.2 Por que usar loops

Um loop de contorno fornece:

- ordem consistente dos vértices;
- conectividade previsível;
- controle da densidade;
- possibilidade de extrusão progressiva;
- topologia mais fácil de validar.

Cada loop deve ter quantidade de amostras consistente ou uma correspondência explícita entre amostras.

### 9.3 Etapas

1. escolher o contorno inicial;
2. reamostrar o contorno para uma quantidade estável de pontos;
3. ordenar os pontos no mesmo sentido;
4. calcular a direção de crescimento;
5. calcular o próximo loop a partir das curvas-guia e da superfície corporal;
6. criar os vértices do novo loop;
7. conectar os loops com faces;
8. validar orientação e área das faces;
9. repetir até alcançar o limite da região;
10. criar ramificações nas zonas previstas;
11. fechar ou conectar aberturas conforme o tipo de roupa.

### 9.4 Conexão entre loops

Para dois loops com `N` vértices correspondentes, conectar cada segmento:

```python
for i in range(N):
    j = (i + 1) % N
    face = (loop_a[i], loop_a[j], loop_b[j], loop_b[i])
    create_face(face)
```

A orientação precisa ser consistente. Se as normais ficarem invertidas, corrigir a ordem dos vértices antes de continuar.

### 9.5 Progressão da extrusão

A posição de cada vértice do novo loop pode ser obtida por:

`p_next = p_current + s * d + c + r`

onde:

- `s` é o passo da extrusão;
- `d` é a direção local de crescimento;
- `c` é a correção para seguir a curva-guia;
- `r` é a correção de folga e colisão.

Não aplicar um deslocamento constante global para toda a peça. A direção deve variar ao longo do contorno e acompanhar a anatomia.

### 9.6 Pseudocódigo

```python
def build_surface_from_loops(initial_loop, guide, body, settings):
    mesh_data = initialize_mesh_data()
    current = resample_and_order(initial_loop, settings.samples)

    mesh_data.add_vertices(current)

    for step in guide.growth_steps:
        target = guide.evaluate_section(step)

        next_loop = []
        for i, point in enumerate(current):
            candidate = interpolate_toward_target(
                point=point,
                target=target[i],
                factor=settings.step_factor
            )

            candidate = apply_region_ease(
                candidate, body, settings.ease
            )

            candidate = project_with_clearance(
                candidate, body, settings.minimum_clearance
            )

            next_loop.append(candidate)

        next_loop = smooth_loop_preserving_landmarks(
            next_loop, guide.landmarks
        )

        mesh_data.add_vertices(next_loop)
        mesh_data.bridge_loops(current, next_loop)
        current = next_loop

        validate_local_geometry(mesh_data)

    return mesh_data
```

O pseudocódigo descreve a lógica; as funções devem ser implementadas e testadas no Blender.

---

## 10. Ramificações: mangas, gola e aberturas

Uma camiseta não pode ser construída corretamente como um tubo simples. O tronco e as mangas formam ramificações.

### 10.1 Regra fundamental

Não criar uma manga como objeto solto para depois sobrepor ao tronco. A região da axila deve ser planejada como uma junção topológica.

### 10.2 Estratégia de junção

1. construir o tronco até uma região de junção definida;
2. reservar um conjunto de faces/arestas para a abertura da manga;
3. remover ou substituir faces internas da zona de junção;
4. extrudar a borda da abertura seguindo o eixo do braço;
5. conectar a região de transição com distribuição controlada de loops;
6. verificar que não existem faces internas duplicadas;
7. verificar a continuidade da superfície.

Se os loops tiverem quantidades diferentes de vértices, usar correspondência por parâmetro de arco ou subdivisão controlada. Não conectar índices arbitrariamente.

### 10.3 Gola

A gola é uma abertura de contorno. Pode ser construída por extrusão do loop da abertura e alteração gradual do raio, da inclinação e da espessura. A borda deve permanecer estável e sem cruzamentos.

### 10.4 Limites da primeira versão

A primeira versão deve priorizar uma camiseta simples. Golas complexas, punhos, costuras decorativas, tecidos dobrados e roupas sobrepostas entram em fases posteriores.

---

## 11. Operações BMesh no Blender

Usar BMesh para manipular a topologia, mas não presumir que uma única operação de extrusão resolva toda a peça.

Operações relevantes:

- criação de vértices, arestas e faces via `bmesh`;
- `bmesh.ops.extrude_edge_only` para extrusão de contornos de arestas;
- `bmesh.ops.extrude_vert_indiv` apenas quando a extrusão individual de vértices for realmente desejada;
- subdivisão controlada para ajustar densidade;
- remoção de duplicatas;
- recálculo de normais;
- dissolução seletiva de arestas desnecessárias.

**Atenção:** `extrude_vert_indiv` pode gerar elementos desconectados e não é o método padrão para construir uma superfície de tecido contínua. Para a roupa, preferir extrusão de loops/bordas e criação explícita de faces de ligação.

A API exata e os argumentos devem ser conferidos na versão do Blender usada pelo projeto. Encapsular chamadas BMesh em funções próprias para facilitar compatibilidade entre versões.

---

## 12. Colisão e prevenção de interseções

A colisão deve ser tratada durante o crescimento da malha e novamente depois da construção.

### 12.1 Verificação durante a extrusão

Para cada vértice candidato:

1. consultar a superfície corporal mais próxima;
2. obter ponto, normal e distância;
3. medir a distância em relação à folga mínima;
4. corrigir o ponto se estiver dentro do corpo ou próximo demais;
5. limitar a correção para evitar saltos e deformações.

Se `q` é o ponto mais próximo no corpo, `n` sua normal externa e `d_min` a folga mínima:

`p_corrected = q + d_min * n`

Essa projeção deve ser aplicada com cuidado. Em regiões côncavas, uma única normal pode apontar para uma direção inadequada. Usar consulta espacial, continuidade das normais e limites de deslocamento.

### 12.2 Estruturas espaciais

Usar BVH para consultas de proximidade e interseção. Reconstruir ou atualizar a estrutura quando a malha corporal mudar.

### 12.3 Verificação final

- nenhum vértice da roupa deve estar dentro do corpo além da tolerância;
- nenhuma face deve atravessar o corpo;
- folga mínima deve ser respeitada dentro da tolerância;
- não permitir correções abruptas que criem pontas ou rugas artificiais.

O Shrinkwrap pode ser usado como etapa auxiliar, mas não deve ser o único sistema de colisão. Ele pode puxar partes da roupa para o lado errado, colapsar volume ou atravessar regiões côncavas.

---

## 13. Simetria

Se a referência e o corpo indicarem uma peça simétrica:

1. construir um lado ou uma estrutura central;
2. refletir os pontos em relação ao plano mediano do corpo;
3. recalcular normais e conectividade;
4. soldar apenas vértices que realmente pertencem à costura central;
5. validar a continuidade.

Não forçar simetria quando a referência mostrar assimetria, como alças diferentes, estampas deslocadas ou recortes laterais.

---

## 14. Espessura e acabamento

A superfície-base representa a camada média ou externa do tecido, conforme a convenção definida pelo projeto.

Depois de validar a superfície:

1. corrigir normais;
2. remover duplicatas;
3. verificar faces degeneradas;
4. adicionar espessura com Solidify ou método equivalente;
5. controlar a direção do deslocamento;
6. verificar colisão novamente após a espessura;
7. aplicar suavização sem apagar contornos importantes.

A espessura não deve ser adicionada antes da validação da superfície-base, pois isso dificulta diagnosticar erros topológicos.

---

## 15. Topologia e qualidade

O `topology_validator` deve verificar:

- componentes conectados;
- bordas abertas esperadas e inesperadas;
- arestas não manifold;
- faces com área próxima de zero;
- vértices duplicados;
- normais inconsistentes;
- faces invertidas;
- auto-interseções;
- densidade excessiva;
- mudanças bruscas de tamanho de polígonos.

Uma peça pode ter aberturas intencionais, como gola, punhos e barra. O validador deve conhecer essas aberturas e não classificá-las automaticamente como defeito.

A malha deve ter densidade suficiente para acompanhar o corpo, mas não deve reproduzir cada irregularidade do scan. Filtrar ruído do scan antes de usar suas normais e seções.

---

## 16. Rig e deformação

A roupa deve acompanhar o personagem em movimento.

Estratégia inicial:

1. obter o Armature do personagem;
2. transferir pesos do corpo para a roupa por proximidade e influência dos ossos;
3. normalizar pesos;
4. limitar influências por vértice;
5. verificar áreas de ombro, axila, cotovelo e quadril;
6. testar poses extremas;
7. registrar interseções e deformações.

A transferência automática de pesos é um ponto de partida, não garantia de deformação correta. Uma camiseta pode exigir correções específicas na axila e nos ombros.

A simulação de tecido pode ser uma fase posterior. Primeiro validar a malha estática e o rig.

---

## 17. Pipeline completo

```text
INÍCIO
  |
  v
Carregar personagem e scan
  |
  v
Validar escala, orientação e malha
  |
  v
Extrair landmarks e seções corporais
  |
  v
Gerar BodyProfile
  |
  v
Carregar imagem frontal da roupa
  |
  v
Segmentar silhueta e detectar pontos-chave
  |
  v
Alinhar imagem ao corpo
  |
  v
Inferir laterais e costas com scan + regras
  |
  v
Gerar Airframe da peça
  |
  v
Criar loops iniciais e curvas-guia
  |
  v
Extrudar loops e conectar faces
  |
  v
Construir ramificações (mangas/gola)
  |
  v
Corrigir folga e colisões
  |
  v
Validar topologia
  |
  v
Adicionar espessura
  |
  v
Transferir pesos do rig
  |
  v
Testar poses e gerar relatório
  |
  v
APROVAR / CORRIGIR PARÂMETROS
```

Se uma etapa falhar, interromper a etapa dependente, preservar os dados intermediários e registrar o erro. Não apagar automaticamente a última versão válida.

---

## 18. Organização sugerida do projeto

Manter a estrutura já existente. A organização abaixo é uma referência para incorporar módulos, não uma ordem para sobrescrever ou mover arquivos existentes.

```text
GARMENT_FORGE_BLENDER/
├── README.md
├── TESTE_BLENDER_PC.md
├── ALGORITMO_EXTRUSAO_PROCEDURAL.md
├── addon/
│   ├── __init__.py
│   ├── body_analyzer.py
│   ├── reference_analyzer.py
│   ├── airframe_builder.py
│   ├── extrusion_garment_builder.py
│   ├── collision_solver.py
│   ├── topology_validator.py
│   ├── garment_fitter.py
│   ├── rig_adapter.py
│   └── test_runner.py
├── schemas/
│   ├── body_profile.schema.json
│   ├── garment_airframe.schema.json
│   └── garment_result.schema.json
├── tests/
│   ├── test_body_profile.py
│   ├── test_reference_alignment.py
│   ├── test_loop_extrusion.py
│   ├── test_topology.py
│   └── test_collision.py
├── examples/
│   ├── reference_images/
│   └── test_reports/
└── generated/
    ├── airframes/
    ├── garments/
    └── reports/
```

Não mover o scanner atual sem antes identificar seus caminhos, dependências e chamadas. O `body_analyzer` deve inicialmente adaptar a saída do scanner existente, sem substituí-lo.

---

## 19. Contratos entre módulos

### BodyProfile

Deve conter:

- transformação e unidade;
- landmarks e confiança;
- seções transversais;
- regiões anatômicas;
- acesso à malha corporal;
- informação de armature, se disponível.

### ReferenceProfile

Deve conter:

- caminho ou referência da imagem;
- resolução;
- máscara ou silhueta;
- pontos-chave;
- contornos;
- transformação de alinhamento;
- confiança e origem das inferências.

### GarmentAirframe

Deve conter:

- categoria da peça;
- loops ordenados;
- curvas-guia;
- regiões e ramificações;
- folgas por região;
- aberturas intencionais;
- metadados de simetria;
- origem dos pontos: scan, referência ou inferência.

### GarmentResult

Deve conter:

- objeto de malha produzido;
- parâmetros utilizados;
- estatísticas topológicas;
- resultado das colisões;
- resultado do teste de rig;
- avisos e erros;
- versão do algoritmo.

Validar os dados na fronteira de cada módulo. Não permitir que um módulo dependa de variáveis globais implícitas.

---

## 20. Testes obrigatórios

### Teste A — scan

- carregar uma cópia do personagem;
- validar orientação, escala e landmarks;
- visualizar seções transversais;
- confirmar que nenhuma alteração foi feita no personagem original.

### Teste B — referência 2D

- carregar uma imagem frontal;
- detectar ou fornecer a silhueta;
- alinhar ombros, pescoço e barra;
- visualizar a projeção sobre o personagem;
- conferir o erro de alinhamento.

### Teste C — extrusão

- gerar loops de baixa densidade;
- extrudar uma sequência curta;
- verificar se as faces estão conectadas;
- confirmar que não foram criados objetos soltos;
- verificar normais e orientação.

### Teste D — camiseta

- gerar tronco;
- abrir gola;
- construir mangas por ramificações;
- fechar a barra conforme o desenho;
- verificar continuidade da superfície.

### Teste E — colisão

- medir distância entre roupa e corpo;
- detectar interseções;
- corrigir e medir novamente;
- verificar a folga em regiões críticas.

### Teste F — rig

- transferir pesos;
- testar pose neutra;
- testar braços elevados;
- testar braços cruzados;
- testar flexão de cotovelos;
- gerar relatório das interseções.

### Critérios mínimos de aprovação

- nenhuma alteração no scan original;
- malha de roupa criada no objeto de saída;
- conectividade coerente nas regiões planejadas;
- aberturas intencionais identificadas;
- sem faces degeneradas;
- sem interseções graves com o corpo na pose neutra;
- folga dentro da tolerância definida;
- relatório salvo;
- parâmetros reproduzíveis.

Não declarar o teste aprovado apenas porque o script executou sem erro. A geometria precisa ser inspecionada e medida.

---

## 21. Estratégia de implementação por fases

### Fase 1 — infraestrutura e leitura

- identificar a saída real do scanner atual;
- criar adaptador para `BodyProfile`;
- validar escala, orientação, landmarks e seções;
- não modificar o scanner original.

### Fase 2 — referência 2D

- carregar imagem;
- obter máscara e pontos-chave;
- alinhar com o corpo;
- gerar projeção frontal;
- registrar incertezas da parte oculta.

### Fase 3 — Airframe

- gerar loops e curvas-guia;
- definir regiões do tronco;
- gerar aberturas;
- visualizar Airframe sem espessura.

### Fase 4 — extrusão contínua

- implementar loops ordenados;
- criar faces de ligação;
- adicionar crescimento progressivo;
- implementar ramificações de mangas;
- validar topologia a cada etapa.

### Fase 5 — colisão e acabamento

- aplicar folga por região;
- resolver interseções;
- adicionar espessura;
- recalcular normais;
- gerar relatório.

### Fase 6 — rig e expansão

- transferir pesos;
- testar poses;
- expandir para calças, calçados e acessórios usando construtores específicos por categoria.

Cada fase deve ter teste real e resultado salvo antes de iniciar a seguinte.

---

## 22. Decisões técnicas importantes

1. **Extrusão por loops, não extrusão individual indiscriminada.** Extrudar vértices isolados pode gerar componentes desconectados. A construção deve criar e conectar faces explicitamente.
2. **Malha contínua onde a peça permitir.** Ramificações como mangas exigem junções topológicas planejadas.
3. **Scanner como fonte anatômica.** Ele fornece o corpo, landmarks e superfícies; não deve inventar detalhes que o scan não contém.
4. **Imagem como fonte de desenho visível.** Ela orienta a silhueta e os detalhes frontais; costas e laterais são inferidas e devem ser identificadas como tais.
5. **Airframe como contrato intermediário.** O construtor não deve interpretar diretamente dados brutos e inconsistentes do scanner e da imagem.
6. **Colisão durante e depois da construção.** Shrinkwrap sozinho não garante ausência de interseções.
7. **Preservação do projeto.** Gerar em objetos e coleções de saída separados; nunca sobrescrever o personagem, o scan ou a última roupa aprovada.
8. **Testes geométricos.** Execução sem exceção não é sinônimo de resultado correto.
9. **Compatibilidade.** Conferir a versão do Blender e encapsular diferenças da API.
10. **Reprodutibilidade.** Salvar parâmetros, versão, origem dos dados e relatório de cada geração.

---

## 23. Requisitos de segurança operacional

- Trabalhar sempre em uma cópia do personagem durante os testes.
- Não apagar ou renomear módulos existentes automaticamente.
- Não sobrescrever uma roupa aprovada sem confirmação.
- Salvar arquivos intermediários em uma pasta de geração específica.
- Em caso de falha, preservar Airframe, parâmetros e log para diagnóstico.
- Não executar scripts recebidos de fontes externas sem inspeção.
- Não declarar integração concluída antes de executar os testes no Blender real.

---

## 24. Próxima tarefa recomendada para a IA que abrir esta pasta

**Não começar criando roupas completas imediatamente.**

Primeiro:

1. ler este documento e `TESTE_BLENDER_PC.md`;
2. inventariar os arquivos reais do projeto;
3. localizar o scanner existente e descobrir seu formato de saída;
4. localizar o kit procedural e identificar as funções que já existem;
5. verificar a versão do Blender-alvo;
6. mapear as dependências e não duplicar módulos;
7. implementar um teste mínimo de extrusão de loops em uma cópia do personagem;
8. produzir uma malha de teste com faces conectadas;
9. medir conectividade, normais e colisão;
10. registrar resultados e só então integrar o construtor ao Airframe real.

### Resultado esperado do primeiro protótipo

Uma camiseta simples, gerada a partir de um scan e de uma imagem frontal, com:

- tronco construído por loops extrudados;
- mangas conectadas por ramificações;
- gola e barra identificadas;
- laterais e costas inferidas a partir do scan;
- folga configurável;
- malha validada;
- relatório de teste.

**Definição de pronto:** o protótipo só estará pronto quando gerar no Blender uma malha utilizável e verificável, não apenas quando produzir um arquivo Python ou executar sem erro.
