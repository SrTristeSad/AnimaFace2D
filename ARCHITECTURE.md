# Arquitetura

## Composição e lip-sync — 23/12/2026
- core/appearance.py: FaceAppearance validada, opcional no FaceRig, persistência v4. FacePose acrescenta direção do olhar por olho e formas labiais de arredondamento/alargamento.
- engine/composition.py: composição pós-warp, contornos Catmull-Rom das feições deformadas, máscaras locais superamostradas, cor/íris/pupila, pele amostrada para pálpebras e cavidade/dentes/língua. Alfa do resultado da imagem original é preservado.
- core/viseme.py: LipTrack imutável com segmentos temporais, mapa fonema→visema e interpolação de poses contínua.
- io/lipsync.py: valida WAV PCM, reduz a mono/16 kHz, reconhece fonemas pelo PocketSphinx; dependência opcional. Sem fallback fictício.
- ui/appearance_editor.py: configura aparência do fitting. ui/lipsync_dialog.py: edição temporária de visemas, análise QThread e prévia com relógio QMediaPlayer. Ainda não integra timeline ou persistência de áudio. Modelos/voz não são distribuídos no repositório.

## Implementação atual — 23/12/2026
- core/face.py: FaceRig imutável com 26 pontos normalizados da imagem de origem, FacePose contínua e blend smoothstep; core/mask.py: traços imutáveis de máscara.
- engine/warp.py: Delaunay em 2D, oito âncoras de borda, reamostragem afim por triângulo, RGBA premultiplicado, redução da intensidade se área assinada inverter/esticar. Não é triangulação restrita anatômica nem modelo 3D.
- engine/mask.py: rasteriza ocultação/restauração, multiplica alfa original. Modelo vetorial de traços, limite de 256 traços de até 512 pontos cada.
- app/controller.py: aplica a máscara à origem; deformação antes dos ajustes; fornece fitting e prévia; comandos de rig/máscara suportam undo/redo. SciPy é importado apenas quando malha usada.
- ui/face_editor.py, ui/mask_editor.py: diálogos desktop nativos, controles reais; prévia facial 512 px, fitting 768 px, máscara 1024 px. Os ajustes de pose são diagnósticos, não timeline.
- io/project_file.py: versão máxima 3, salva 2 quando não existem campos novos, lê versões 1–3 e rejeita nova configuração numa versão antiga.
- Render de animação futuro: reutilizar controller.render_face e cache de topologia, em vez de novo motor. Medições não incluem a interface completa.

Descrição da arquitetura planejada. Esta é a versão **proposta** da Etapa 0. Será validada na Etapa 1, quando houver código.

## Camadas e regra de dependência

```
┌─────────────────────────────────────────────┐
│ ui/        Painéis, menus, timeline, palco  │  PySide6
├─────────────────────────────────────────────┤
│ app/       Casos de uso, histórico (undo),  │  sem Qt
│            jobs assíncronos, comandos        │
├─────────────────────────────────────────────┤
│ engine/    Deformação, animação, visemas,   │  NumPy, SciPy
│            olhos, boca, expressões           │
├─────────────────────────────────────────────┤
│ core/      Modelos de dados puros:          │  sem dependências
│            Personagem, Malha, Parâmetro,     │  de UI ou de I/O
│            Clipe, Timeline, Projeto          │
├─────────────────────────────────────────────┤
│ io/        Projeto (.af2d), imagens, áudio, │  Pillow, OpenCV,
│            exportação, FFmpeg, Rhubarb       │  FFmpeg (processo)
└─────────────────────────────────────────────┘
```

Regras:

1. `core/` não importa nada das outras camadas.
2. `engine/` depende apenas de `core/`.
3. `app/` orquestra `core/`, `engine/` e `io/`. Não importa `ui/`.
4. `ui/` chama `app/`. Não manipula diretamente a malha, o renderizador ou o FFmpeg.
5. `io/` não conhece a interface.

Essas regras cumprem a seção 7 do prompt-mestre: separar dados, lógica de animação e interface, e evitar dependências circulares. A regra de camadas será verificada por teste automatizado na Etapa 1.

## Módulos (mapeamento para as seções do prompt-mestre)

| Módulo | Camada | Responsabilidade |
|---|---|---|
| `core.character` | core | Personagem: imagem de referência, pontos, malha, grupos, máscaras |
| `core.mesh` | core | Vértices 2D, arestas, triângulos, UV, pesos |
| `core.parameters` | core | Parâmetros faciais com identificador, valor padrão, mínimo, máximo, interpolação |
| `core.image_asset` | core | Imagem de origem guardada no projeto e camada que a usa; limites de tamanho |
| `core.image_adjustments` | core | Ajustes não destrutivos da camada, com validação de intervalo e recorte |
| `core.timeline` | core | Trilhas, clipes, chaves, intervalos |
| `engine.warp` | engine | Triangulação e deformação piecewise affine; detecção de triângulos invertidos |
| `engine.eyes` | engine | Olhos: íris, pupila, pálpebras, piscadas, direção do olhar |
| `engine.mouth` | engine | Boca, dentes, língua, máscaras de camadas internas |
| `engine.expressions` | engine | Expressões como combinação de parâmetros com intensidades |
| `engine.visemes` | engine | Eventos de visemas, coarticulação, transições |
| `engine.animator` | engine | Avaliação de clipes e curvas em um tempo; determinismo |
| `engine.head` | engine | Movimento aparente da cabeça por deformação 2D |
| `engine.image_source` | engine | Leitura e validação de imagens de origem com Pillow |
| `engine.image_cache` | engine | Cache de imagens decodificadas com limite de memória (TD-014) |
| `engine.adjustments` | engine | Aplicação dos ajustes, sempre a partir da imagem original |
| `engine.render` | engine | Composição de camadas em um quadro |
| `app.controller` | app | Sessão do projeto: abrir, salvar, importar imagens, alterar ajustes, renderizar camada |
| `app.commands` | app | Comandos com desfazer e refazer; agrupamento de movimentos contínuos |
| `app.autotmotion` | app | Perfis de Auto Motion, aplicados sobre a timeline |
| `app.facepuppet` | app | Captura do mouse, gravação de clipes de movimento |
| `app.export` | app | Plano de exportação e progresso |
| `io.project_file` | io | Leitura e escrita do contêiner `.af2d` (versões 1 e 2), validação, migração |
| `io.error_log` | io | Registro de erros em arquivo, fora do projeto (TD-015) |
| `io.media` | io | Imagens, áudio decodificado, forma de onda |
| `io.lipsync` | io | Interface para o motor de visemas. Implementação inicial: Rhubarb (processo externo) |
| `io.ffmpeg` | io | Codificação de vídeo e mixagem de áudio em processo externo |
| `ui.stage` | ui | Palco: visualização, zoom, deslocamento, fundo em xadrez para transparência |
| `ui.adjustments_panel` | ui | Painel de ajustes da camada ativa |
| `ui.timeline` | ui | Timeline com zoom, rolagem, trilhas e edição de clipes |
| `ui.panels` | ui | Painéis de ferramentas |
| `ui.content` | ui | Content Manager |
| `ui.dialogs` | ui | Diálogos de importação e exportação |

## Fluxo de quadro

```
Clock (tempo do áudio ou do relógio de animação)
  │
  ▼
Animator.evaluate(t) ──► valores dos parâmetros em t
  │
  ▼
Expressions + Head + Eyes + Mouth ──► posições dos pontos de controle
  │
  ▼
Warp.apply(malha, posições) ──► vértices deformados
  │
  ▼
Render.compose(camadas, fundo, máscaras) ──► imagem do quadro
  │
  ▼
Stage (tela)      ou      Export (quadro enviado ao codificador)
```

O mesmo caminho serve para reprodução na tela e para exportação. A exportação renderiza quadros fora da tela, sem captura de tela, o que atende à seção 31 do prompt-mestre.

## Tempo e sincronização

- Há um único relógio de referência, em segundos, derivado do áudio quando há áudio. Reprodução e exportação usam esse mesmo relógio.
- A avaliação de animação é determinística: mesmo tempo e mesmo projeto produzem o mesmo quadro. Aleatoriedade usa semente registrada no projeto.
- Análise de áudio, lip sync e exportação rodam fora da thread da interface.

## Threads e processos

| Tarefa | Onde roda | Motivo |
|---|---|---|
| Interface | Thread principal | Requisito do Qt |
| Análise de áudio | Processo separado ou pool | Não bloquear a interface (seção 19) |
| Lip sync (Rhubarb) | Processo externo | Isolamento de falhas |
| Exportação | Pool de trabalho com cancelamento | Progresso real e cancelamento (seção 31) |
| FFmpeg | Processo externo | Codificação e mixagem |

## Histórico (desfazer e refazer)

Cada alteração de estado é um comando com `do` e `undo`. Movimentos contínuos (arrastar um ponto, por exemplo) são agrupados em um único comando ao soltar o mouse. Isso evita centenas de entradas no histórico (seção 30).

## Formato de projeto

Ver `TECH_DECISIONS.md`, TD-006. A camada `io.project` valida a versão do formato antes de carregar qualquer dado.

## Pontos ainda abertos

- Estrutura exata de pontos de controle: definida pela pesquisa de deformação (Etapa 4).
- Sistema de máscaras: forma de armazenamento (raster ou vetor) a decidir na Etapa 2.
- Escolha entre renderização por `QPainter` e OpenGL: Etapa 4 (TD-003).

## Núcleo facial nativo (0.1.1)

`FaceMesh` preserva a interface e os dados normalizados. A triangulação Delaunay continua no SciPy; a extensão CPython C++17 `engine/_face_native` recebe buffers imutáveis dos 34 vértices e até 64 triângulos. Calcula as poses e o recuo de intensidade contra inversão/expansão da malha; rasteriza por linhas em RGBA com interpolação bilinear de alfa pré-multiplicado e caminho rápido opaco. Aloca um buffer de saída por render e libera o GIL durante a rasterização. Composição virtual, ajustes, timeline, projetos, áudio e Qt permanecem na camada Python. A extensão é obrigatória no executável distribuído; a referência Python permanece disponível para comparação e desenvolvimento a partir do fonte. O formato de projeto não mudou.

## Interface Lua 0.2.0 (prévia)

Uma única implementação C++ de deformação/rasterização permanece em `src/animaface2d/engine/native/face.cpp`: com AF_STANDALONE usa C ABI sem CPython; sem esse define constrói o adaptador legado para regressão. A ABI tem comprimentos explícitos, validação RGBA, CRC32 e funções de arquivo Unicode/rename atômico. `desktop/af/rig.lua` usa Delaunay Bowyer-Watson, valida a cobertura de 58 triângulos e controla grupos e histórico. `desktop/main.lua` é a interface LÖVE; módulos isolam render, pose, WAV e ZIP/JSON. Nenhuma dependência Python no runtime/bundle Lua. Dados anteriores preservados em ZIP, com avisos explícitos para recursos não visualizados.
