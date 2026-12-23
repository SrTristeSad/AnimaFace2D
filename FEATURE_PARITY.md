# Matriz de equivalência funcional

Matriz de recursos do CrazyTalk 8 aplicáveis ao modo 2D, conforme a seção 33 do prompt-mestre.

## Como ler esta matriz

Cada recurso tem **dois estados separados**, para evitar que uma funcionalidade seja considerada pronta apenas porque aparece na lista:

- **Documentação**: o que se sabe sobre o recurso original.
  - `Confirmado`: lido em página oficial nesta pesquisa.
  - `Confirmado (CT7)`: lido no manual da versão anterior. Precisa de confirmação no CT8.
  - `Parcial`: nome ou menção encontrados, sem detalhe suficiente.
  - `Não confirmado`: citado pelo prompt-mestre, sem evidência na documentação lida.
  - `Não investigado`: ainda não pesquisado.
  - `Não aplicável`: exclusivo de 3D.
- **Implementação**: estado do desenvolvimento, conforme os estados da seção 33 do prompt. Estados de implementação conferidos na auditoria de 23/12/2026; os itens planejados não têm implementação comprovada.

Recursos que aparecem no prompt-mestre mas não têm correspondência no CT8 estão na seção "Requisitos sem correspondência no CT8", no fim.

## Criação de ator 2D

| ID | Recurso original | Fonte | Aplicável 2D | Documentação | Implementação |
|---|---|---|---|---|---|
| FP-001 | Create New Actor, botão 2D | CT8 Creating 2D Actor | Sim | Confirmado | Parcial (configuração facial da camada; sem assistente) |
| FP-002 | Formatos de entrada: jpg, jpe, jpeg, png, bmp, tga, gif | CT8 Creating 2D Actor | Sim | Confirmado | Parcial (testado: PNG, JPG, BMP e WebP; TGA e GIF pendentes) |
| FP-003 | Recomendação de imagem frontal e sem inclinação | CT8 Creating 2D Actor | Sim | Confirmado | Planejado |
| FP-004 | Creating Actor Wizard (assistente em etapas) | CT8 Creating 2D Actor | Sim | Confirmado | Planejado |
| FP-005 | Etapa Image Processing | CT8 Creating 2D Actor | Sim | Confirmado | Planejado |
| FP-006 | Auto Fit Anchor Points | CT8 Creating 2D Actor; CT7 Automatic Image Fitting | Sim | Parcial | Planejado |
| FP-007 | Face Fitting | CT8 Creating 2D Actor | Sim | Parcial | Parcial (26 pontos manuais, malha visível, zoom e pan; sem escala/rotação de grupos) |
| FP-008 | Specifying Face Orientation and Style | CT8 Creating 2D Actor; CT7 Face Orientation | Sim | Confirmado (CT7) | Planejado |
| FP-009 | VividEye Technology for 2D Actors (olhos e dentes virtuais) | CT8 Creating 2D Actor; CT7 VividEye | Sim | Parcial | Parcial (olhos, boca e dentes virtuais próprios, sem biblioteca pronta) |
| FP-010 | Mouth Settings | CT8 Creating 2D Actor; CT7 Mouth Settings (só o título; parâmetros não obtidos) | Sim | Parcial | Planejado |
| FP-011 | Editing the Background Mask: pintar áreas indesejadas para mascarar; aplicar com OK | CT8 Editing the Background Mask | Sim | Confirmado | Testado (máscara manual de ocultação e restauração) |
| FP-012 | Background Settings: cor sólida pelo painel Select Color, com sliders RGB, e opção Actor Only | CT7 Background Image; CT8 não localizado | Sim | Confirmado (CT7) | Planejado |
| FP-013 | Formato de entrada WebP | Prompt-mestre | Sim | Não confirmado | Testado (Etapa 2) |
| FP-014 | Auto Mode de máscara: traçado aproximado do ator; estimativa de bordas a partir de traços não fechados | CT8 Auto Mode | Sim | Confirmado | Planejado |
| FP-015 | Manual Mode de máscara, com refinamento a partir da máscara do Auto Mode | CT8 Auto Mode | Sim | Confirmado | Parcial (pincel manual; não depende de Auto Mode ainda) |
| FP-016 | Importação de canal alfa predefinido (BMP de 32 bits, TGA ou PNG) | CT8 Editing the Background Mask | Sim | Confirmado | Planejado |
| FP-017 | PNG sem camada de fundo como alternativa à máscara | CT8 Editing the Background Mask | Sim | Confirmado | Testado (alfa de PNG preservado pelo motor) |
| FP-018 | Navegação no editor de máscara: Pan, Zoom In, Zoom Out, Actual Size, Fit to Window e Magnify | CT8 Editing the Background Mask | Sim | Confirmado | Parcial (pan, zoom, fit na máscara; sem magnificação retangular) |
| FP-019 | Ferramentas do Auto Mode: Actor Brush, Background Brush, Preview (com fundo quadriculado) e Edge Blur | CT8 Auto Mode | Sim | Confirmado | Planejado |

## Olhos

| ID | Recurso original | Fonte | Aplicável 2D | Documentação | Implementação |
|---|---|---|---|---|---|
| FP-020 | Eyeball Transform: seleção de olho (Left, Right ou Both), alvo Iris ou White, Move e Scale | CT7 Eyeball Transform | Sim | Confirmado (CT7) | Parcial (olhar independente, tamanho da íris/pupila) |
| FP-021 | Eyeball Iris Color e Eyeball Whites | CT7 Colors of Eyeball | Sim | Confirmado (CT7) | Testado (cores independentes, esclera, pupila) |
| FP-022 | Eye Template Gallery (galeria de olhos) | CT6 Eye Template Gallery | Sim | Parcial (CT6) | Planejado |
| FP-023 | Piscadas, direção do olhar, fechar e abrir | Prompt-mestre | Sim | Não confirmado | Parcial (pálpebras manuais, olhar independente, sem piscada automática) |

## Boca e sincronização labial

| ID | Recurso original | Fonte | Aplicável 2D | Documentação | Implementação |
|---|---|---|---|---|---|
| FP-030 | Trilha Lips vinculada à trilha Voice | CT8 Animation Tracks (lips) | Sim | Confirmado | Testado (voz e Lips vinculados no formato v5) |
| FP-031 | Lips Editor (aberto por duplo clique na trilha) | CT8 Animation Tracks (lips) | Sim | Confirmado | Testado (editor de visemas e duplo clique na timeline) |
| FP-032 | Criação de chaves labiais por duplo clique nas células | CT8 Animation Tracks (lips) | Sim | Confirmado | Parcial (divisão de segmento e edição do visema existente) |
| FP-033 | Expressiveness (intensidade do movimento labial) | CT8 Animation Tracks (lips) | Sim | Confirmado | Testado (intensidade labial 0–1 persistente) |
| FP-034 | Visemas: B.M.P, EE, Ih, Ah, Oh, W_OO | CT8 Animation Tracks (lips) | Sim | Confirmado (lista possivelmente incompleta) | Parcial (11 formas próprias, incluindo repouso) |
| FP-035 | Lip-sync constraint over the Auto Motion | CT8 Animation Tracks (lips) | Sim | Confirmado | Planejado |
| FP-036 | Arrastar e duplicar chaves labiais | CT8 Animation Tracks (lips) | Sim | Confirmado | Planejado |
| FP-037 | Visemas adicionais do projeto (MBP, FV, L, dentais, arredondados, repouso) | Prompt-mestre | Sim | Não confirmado | Planejado |
| FP-038 | Texto para fala (Converting Text to Speech) como uma das quatro formas de adicionar voz | CT8 Adding Voice to a Character | Sim | Confirmado (método) | Planejado |
| FP-039 | Análise automática de fala para visemas | Prompt-mestre (Rhubarb como candidato) | Sim | Não confirmado no CT8 | Parcial (PT-BR Vosk + IPA; roteiro guiado 12/13 palavras vs 2/13 sem roteiro em uma frase sintética; fronteiras acústicas aproximadas) |
| FP-040 | Gravação pelo microfone (Sound Recorder) como forma de adicionar voz | CT8 Adding Voice to a Character | Sim | Confirmado | Parcial (captura QAudioSource implementada; PCM e erro sem microfone testados; hardware Windows pendente) |
| FP-041 | Importação de arquivos WAV, MP3, M4A e AIFF | CT8 Adding Voice to a Character | Sim | Confirmado | Parcial (WAV PCM; outros formatos pendentes) |
| FP-042 | Talking Scripts (ct7Script e CTS) | CT8 Adding Voice to a Character | Sim | Confirmado (nome) | Planejado |
| FP-043 | Após gerar a voz, escolha do modo de carregamento: Idle Motion ou Auto Motion | CT8 Adding Voice to a Character | Sim | Confirmado | Testado (escolha Falar, Escutar, Apenas Lip-sync antes/depois da análise) |
| FP-044 | Vozes, velocidade, volume e tonalidade do texto para fala | Prompt-mestre; não encontrados no CT8 | Sim | Não confirmado | Planejado |

## Auto Motion

| ID | Recurso original | Fonte | Aplicável 2D | Documentação | Implementação |
|---|---|---|---|---|---|
| FP-050 | Auto Motion, movimento gerado a partir do áudio | Página oficial Auto Motion | Sim | Confirmado | Testado (perfil RMS real, movimentos determinísticos 2D) |
| FP-051 | Categorias Talk, Sing, Listen, Fun, Dance, Functional | Página oficial Auto Motion | Sim (ver observação) | Confirmado | Parcial (Falar/Escutar; outras categorias fora do escopo aprovado) |
| FP-052 | Modo "Lip Sync Only" (Talk e Listen estão confirmados como Mode Settings) | CT8 Auto Motions e Idle Motions | Sim | Confirmado (CT8 mantém idle; aqui modo estrito) | Testado (desliga movimentos automáticos e preserva chaves manuais) |
| FP-053 | Smooth (suavização das oscilações da amplitude de voz) | CT8 Auto Motion Settings | Sim | Confirmado | Testado (suavização triangular configurável) |
| FP-054 | Spring (rebote e amortecimento após pico de voz) com Hard ou Soft | CT8 Auto Motion Settings | Sim | Confirmado | Planejado |
| FP-055 | Threshold (faixa morta: só picos fora da faixa movem o ator) | CT8 Auto Motion Settings | Sim | Confirmado | Testado (limiar configurável) |
| FP-056 | Time Offset (atraso) | Página de marketing Auto Motion; não encontrado no painel CT8 | Sim | Parcial | Planejado |
| FP-057 | Motion Curve (no CT8 aparece como Smooth Style, com opção Curve) | Página de marketing Auto Motion; CT8 Auto Motion Settings | Sim | Parcial | Planejado |
| FP-058 | Ping-Pong | Página de marketing Auto Motion; não encontrado no painel CT8 | Sim | Parcial | Planejado |
| FP-059 | Blend Motion (no CT8 aparece como blending de clipe de movimento, aba Parts, Pro) | Página de marketing; CT8 Auto Motion Settings | Sim | Parcial | Planejado |
| FP-060 | Auto Motions clássicos 2D (cabeça, olhos, expressões) | Página oficial Auto Motion | Sim | Confirmado | Testado (cabeça, olhos, sobrancelhas e piscar; intensidade por região) |
| FP-061 | Lip-sync constraint no painel Auto Motion Settings (botão Apply) | CT8 Animation Tracks (lips) | Sim | Confirmado | Parcial (restrição de mandíbula por visema na v6; não replica painel proprietário) |
| FP-062 | Auto Motion com movimento de corpo e ombros em 3D | Página oficial Auto Motion | Não | Não aplicável | Não aplicável |
| FP-129 | Strength: intensidade do movimento (0 a 100 por parte, ou -100 a 100 para partes de duas direções) | CT8 Auto Motion Settings; CT8 Parts Movements | Sim | Confirmado | Parcial (intensidade global e controles diagnósticos na malha; não Auto Motion) |
| FP-130 | Smooth Style: Linear, Ease Out, Ease Out 2, Ease In, Ease In 2 e Curve | CT8 Auto Motion Settings (aba Global, Pro) | Sim | Confirmado | Planejado |
| FP-131 | Sample Rate: quadros entre amostras; valores menores seguem mais de perto o caminho original | CT8 Auto Motion Settings (aba Global, Pro) | Sim | Confirmado | Planejado |
| FP-132 | Mode Settings: Talk ou Listen | CT8 Auto Motion Settings (aba Global, Pro) | Sim | Confirmado | Planejado |
| FP-133 | Partes faciais no Auto Motion: sobrancelhas, pálpebras, íris (posição, direção, velocidade e rotação), asas do nariz, bochechas, lábios e mandíbula | CT8 Parts Movements for Auto Motion Settings Panel | Sim | Confirmado | Parcial (mandíbula, pálpebras, sobrancelhas e boca; sem Auto Motion) |
| FP-134 | Partes superiores no Auto Motion: cabeça, ombros e corpo (horizontal, vertical, frente e trás; rotação na cabeça e no corpo) | CT8 Parts Movements for Auto Motion Settings Panel | Sim | Parcial | Planejado |
| FP-135 | Edições Standard e Pro: Standard mostra só os controles deslizantes; Pro tem as abas Global e Parts | CT8 Auto Motion Settings | Sim | Confirmado | Planejado |

Observação sobre FP-051: as categorias "Sing", "Fun" e "Dance" estão confirmadas, mas o prompt-mestre não as menciona. O projeto deve decidir em qual etapa entram. Por ora, ficam fora do escopo mínimo e são registradas como candidatas.

## Face Puppet

| ID | Recurso original | Fonte | Aplicável 2D | Documentação | Implementação |
|---|---|---|---|---|---|
| FP-070 | Botão Face Puppet na barra de ferramentas | CT8 Full Face Control Puppeteering | Sim | Confirmado | Planejado |
| FP-071 | Pré-requisito: voz aplicada com idle ou auto motion | CT8 Full Face Control Puppeteering | Sim | Confirmado | Planejado |
| FP-072 | Seleção de perfil em Face Animation Profile | CT8 Full Face Control Puppeteering | Sim | Confirmado | Planejado |
| FP-073 | Predefinidos em Full Face Control (1_Human_Male, 2_Human_Female, perfis cartoon) | CT8 Full Face Control Puppeteering; CT7 usa nomes 1_Chuck e 2_Gwynn | Sim | Confirmado | Planejado |
| FP-074 | Controle por movimento do mouse, com cruz de posição neutra | CT8 Full Face Control Puppeteering | Sim | Confirmado | Planejado |
| FP-075 | Pré-visualização com Espaço | CT8 Full Face Control Puppeteering | Sim | Confirmado | Planejado |
| FP-076 | Gravação com botão Record e Espaço | CT8 Full Face Control Puppeteering | Sim | Confirmado | Planejado |
| FP-077 | Gravação em meia velocidade com Enter | CT8 Full Face Control Puppeteering | Sim | Confirmado | Planejado |
| FP-078 | Atalho Ctrl+Shift+Espaço (Windows) para gravar | CT8 Full Face Control Puppeteering | Sim | Confirmado | Planejado |
| FP-079 | Resultado salvo como clipe de movimento na Motion Track | CT8 Full Face Control Puppeteering | Sim | Confirmado | Planejado |
| FP-080 | Sensibilidade, suavidade e seleção de regiões | Prompt-mestre; não encontradas no CT8 nem no CT7 | Sim | Não confirmado | Planejado |
| FP-081 | Gravação parcial e combinação com trilhas existentes | Prompt-mestre | Sim | Não confirmado | Planejado |
| FP-082 | Modos de gravação Standard (botões Preview ou Record e Espaço) e Shortcut | CT7 Full Face Control Puppeteering | Sim | Confirmado (CT7) | Planejado |

## Timeline

| ID | Recurso original | Fonte | Aplicável 2D | Documentação | Implementação |
|---|---|---|---|---|---|
| FP-090 | Trilha Voice com forma de onda | CT8 Animation Tracks (lips) | Sim | Confirmado | Testado (forma de onda da montagem PCM, múltiplos clipes de voz) |
| FP-091 | Motion Track (clipes de movimento) | CT8 Full Face Control Puppeteering | Sim | Confirmado (menção) | Testado (clipes independentes da biblioteca com posição, duração, intensidade, duplicação e remoção; chaves manuais preservadas) |
| FP-092 | Trilhas Head, Face, Eye, Shoulder, Lip Options, Music e Auto Motion (Head, Face, Eye e Shoulder são Pro). Não há trilha de Expressões: a parte de expressões fica em Face | CT8 Introducing the Timeline | Sim | Confirmado | Parcial (voz, visemas, expressões, movimentos, atividade automática e clipes; demais trilhas ausentes) |
| FP-093 | Loop (copiar e colar) e Repeat (arrastar a borda direita) e Speed; só nas trilhas Voice e Motion Clip. Menu Function não descrito | CT8 Introducing the Timeline | Sim | Confirmado | Parcial (divisão, recorte, reposicionamento, duplicação e remoção de voz; edição por diálogo; velocidade/arraste pendentes) |
| FP-094 | Play/Pause com Espaço, Stop com vírgula, Current Frame, zoom com + e -, Actual Size (30 fps), Fit to Window e Auto Hide Playbar | CT8 Introducing the Timeline | Sim | Confirmado | Parcial (play/pause, navegação por quadro, FPS, zoom, atalhos na trilha; homologação de áudio e demais modos pendentes) |
| FP-136 | Trilhas do CT8: Collect Clip, Transform, Motion Clip, Transform Body, Head, Face, Eye, Shoulder, Voice, Lips, Lip Options, Auto Motion, Physics (só 3D) e Music. Várias são Pro | CT8 Introducing the Timeline | Sim | Confirmado | Planejado |
| FP-137 | Chaves por duplo clique em área vazia das trilhas Transform Body, Head, Face, Eye, Shoulder e Lips (Voice não aparece na lista do CT8) | CT8 Introducing the Timeline | Sim | Confirmado | Parcial (duplo clique em visema, expressão e movimento) |
| FP-138 | Marcadores de intervalo de reprodução e de exportação na timeline | CT8 Introducing the Timeline | Sim | Confirmado | Planejado |
| FP-139 | Face Key Editor (Pro), para editar chaves faciais | CT7 Introducing the Timeline | Sim | Confirmado (nome, CT7) | Planejado |
| FP-140 | Fundo por imagem pela aba Background do Content Manager (CT7). Pode-se usar a imagem original ou outra imagem | CT7 Background Image | Sim | Confirmado (CT7) | Planejado |
| FP-141 | Fundo transparente como opção de cena | Prompt-mestre; a página CT7 não cita; no CT8 a questão aparece em fóruns, sem resposta documental | Sim | Não confirmado | Planejado |
| FP-142 | Calibração de olhos, dentes e língua (profundidade e rotação), exclusiva da cabeça 3D | CT8 Calibrating Eyeballs, Teeth and Tongue | Não | Não aplicável | Não aplicável |
| FP-143 | Trilha Lip Options | CT8 Introducing the Timeline | Sim | Parcial (nome) | Planejado |
| FP-144 | Collect Clip: clicar e arrastar sobre um intervalo (Pro) | CT8 Introducing the Timeline | Sim | Confirmado | Planejado |
| FP-145 | Trilha Physics, com modo Real-time ou By Frame | CT8 Introducing the Timeline | Não | Não aplicável | Não aplicável |

## Exportação

| ID | Recurso original | Fonte | Aplicável 2D | Documentação | Implementação |
|---|---|---|---|---|---|
| FP-100 | Vídeo AVI, MPEG-4 e WMV | CT8 página de saída | Sim (a confirmar para 2D) | Confirmado | Parcial (MP4 H.264/AAC local verificado; AVI e WMV pendentes) |
| FP-101 | MOV para composição (Mac) | CT8 página de saída | Não definido para o alvo Windows | Confirmado | Planejado |
| FP-102 | Imagens BMP, JPG, TGA e PNG | CT8 página de saída | Sim (a confirmar para 2D) | Confirmado | Parcial (PNG RGBA ou fundo sólido, quadro atual; outros formatos pendentes) |
| FP-103 | Sequências com canal alfa em TGA ou PNG | CT8 página de saída | Sim (a confirmar para 2D) | Confirmado | Testado (sequência PNG com alfa, nomes numerados, cancelamento) |
| FP-104 | Resolução até 4K e resolução personalizada | CT8 página de saída | Sim (a confirmar para 2D) | Confirmado | Testado (resolução personalizável até 4096 por lado, proporção preservada; 4K não medido) |
| FP-105 | MP4 (equivalente a MPEG-4) | Prompt-mestre | Sim | Parcial | Testado (MP4 sincronizado com áudio, FFmpeg local, ffprobe e decodificação de áudio) |
| FP-106 | Exportação de áudio WAV | Prompt-mestre | Sim | Não confirmado | Planejado |
| FP-107 | Frame rates 24, 25, 30, 50 e 60 FPS | Prompt-mestre | Sim | Não confirmado | Testado (FPS 1–60 de saída, tempo i/fps) |
| FP-108 | WebM, GIF e outros formatos | Prompt-mestre | Sim | Não confirmado | Planejado |

## Recursos do CT8 ainda não investigados

| ID | Recurso | Fonte | Aplicável 2D | Documentação | Implementação |
|---|---|---|---|---|---|
| FP-110 | Content Manager: abas de categoria; aplicar por arrastar ou pelo botão Apply; Add cria template Custom | CT8 Content Manager and Scene Manager | Sim | Confirmado | Parcial (biblioteca local de personagens, busca, guardar/aplicar e importar/exportar; sem abas multirrecursos ou arraste) |
| FP-127 | Capture Thumbnail e Load Thumbnail para templates personalizados | CT8 Content Manager and Scene Manager | Sim | Confirmado | Parcial (prévia automática da camada selecionada; captura e imagem personalizada não implementadas) |
| FP-128 | F4 (fn+F4 no Mac) mostra ou oculta o Content Manager | CT8 Content Manager and Scene Manager | Sim | Confirmado | Testado (F4 abre biblioteca de personagens; diálogo fecha pelo botão) |
| FP-111 | Dentes superiores, inferiores, interior da boca e língua | CT7 Teeth Settings (seções Teeth, Throat e Lips); língua não encontrada | Sim | Parcial | Planejado |
| FP-115 | Templates de dentes por faixa etária (adulto, criança, bebê) e por alinhamento (bem ou mal alinhados) | CT7 Mouth Settings; CT8 Mouth Settings não lido | Sim | Confirmado (CT7) | Planejado |
| FP-116 | Painel Teeth Settings com seções Teeth, Throat e Lips | CT7 Teeth Settings | Sim | Confirmado (CT7) | Planejado |
| FP-117 | Dentes: escala X e Y e rotação | CT7 Teeth Settings | Sim | Confirmado (CT7) | Planejado |
| FP-118 | Cor dos dentes: brilho, contraste, matiz e saturação | CT7 Teeth Settings | Sim | Confirmado (CT7) | Planejado |
| FP-119 | Cantos dos lábios (esquerdo e direito), para nivelar a linha da boca | CT7 Lips Settings | Sim | Confirmado (CT7) | Planejado |
| FP-126 | Force to Close: fechar boca aberta; exige pontos de controle labiais corretos | CT7 Lips Settings | Sim | Confirmado (CT7) | Planejado |
| FP-112 | Cenário: cor sólida e fundo por imagem a partir do Content Manager (aba Background no CT7) | CT7 Background Image; CT8 não localizado | Sim | Parcial | Planejado |
| FP-113 | Configurações de olhos individuais do CT8 | CT8 não lido | Sim | Não investigado | Planejado |
| FP-114 | Atalhos de teclado do editor de ator 2D | CT8 não lido | Sim | Não investigado | Planejado |

## Recursos 3D do CT8 (fora do escopo)

| ID | Recurso | Fonte | Aplicável 2D | Documentação | Implementação |
|---|---|---|---|---|---|
| FP-120 | 3D Head Creation | Página oficial CT8 (Welcome) | Não | Não aplicável | Não aplicável |
| FP-121 | Criação de ator 3D (Creating 3D Actor) | CT8 manual | Não | Não aplicável | Não aplicável |
| FP-122 | Front Face Fitting e Side Face Fitting (cabeça 3D) | CT8 manual | Não | Não aplicável | Não aplicável |
| FP-123 | Actor Styles (categoria do Content Manager, só para ator 3D) | CT8 Content Manager and Scene Manager | Não | Não aplicável | Não aplicável |
| FP-124 | Atmosphere (categoria do Content Manager, só para ator 3D) | CT8 Content Manager and Scene Manager | Não | Não aplicável | Não aplicável |
| FP-146 | Recorte (crop) da imagem de origem, em pixels | Prompt-mestre, Etapa 2; não localizado no CT8 nesta pesquisa | Sim | Não confirmado | Testado (Etapa 2) |
| FP-147 | Espelho horizontal e vertical da imagem | Prompt-mestre, Etapa 2; não localizado no CT8 nesta pesquisa | Sim | Não confirmado | Testado (Etapa 2) |
| FP-148 | Rotação de -180 a 180 graus | Prompt-mestre, Etapa 2; não localizado no CT8 nesta pesquisa | Sim | Não confirmado | Testado (Etapa 2) |
| FP-149 | Escala de 10% a 400% | Prompt-mestre, Etapa 2; não localizado no CT8 nesta pesquisa | Sim | Não confirmado | Testado (Etapa 2) |
| FP-150 | Brilho, contraste, saturação e transparência | Prompt-mestre, Etapa 2; não localizado no CT8 nesta pesquisa | Sim | Não confirmado | Testado (Etapa 2) |
| FP-151 | Orientação EXIF aplicada na importação (fotos de celular) | Prompt-mestre, Etapa 2; não localizado no CT8 nesta pesquisa | Sim | Não confirmado | Testado (Etapa 2) |

## Requisitos sem correspondência no CT8

Estes itens vêm do prompt-mestre. Não há evidência de que o CT8 os tenha. Ficam como requisitos do projeto, não como equivalência. O prompt-mestre pede que nada seja inventado como funcionalidade do CrazyTalk.

| ID | Requisito | Origem | Situação |
|---|---|---|---|
| RQ-001 | Pontos faciais em número definido pela pesquisa, com edição manual de todos | Prompt-mestre seção 11 | Parcial (26 pontos editáveis, sem autodetecção) |
| RQ-002 | Malha deformável com coordenadas UV, pesos e triangulação restrita | Prompt-mestre seção 12 | Parcial (Delaunay não restrita, UV implícita, âncoras, deformação afim; sem restrição anatômica) |
| RQ-003 | Máscaras com pincel, borracha, suavidade e opacidade | Prompt-mestre seção 17 | Parcial (pincel, restauração, opacidade; suavidade pendente) |
| RQ-004 | Expressões como parâmetros contínuos com combinação de intensidades | Prompt-mestre seção 18 | Testado (7 expressões originais, mistura, intensidades, prévia do rig e chaves; realismo não homologado) |
| RQ-005 | Projeto em formato aberto (ZIP com JSON e recursos) | Prompt-mestre seção 29 | Testado (v8 quando Direção Facial, v7 quando clipes; v1–v7 preservados) |
| RQ-006 | Desfazer e refazer com agrupamento de movimentos contínuos | Prompt-mestre seção 30 | Testado (imagem, ajuste, recorte, máscara, rig, timeline, adicionar personagem, duplicar/substituir e limpar recursos) |
| RQ-007 | Exportação determinística com sementes controláveis | Prompt-mestre seção 25 | Parcial (quadro e escolhas temporais determinísticas; sem garantia de identidade binária de codecs entre máquinas) |
| RQ-DF | Direção Facial por marcações manuais e roteiro | Solicitação de 23/12/2026 (recurso adicional aprovado; não atribuído ao CT8) | Testado (13 atuações, tempos alinhados/estimados/manuais, preservação labial, prévia e exportação; fala natural e Windows pendentes) |

| RQ-REC | Salvamento automático e recuperação após falhas | Prompt-mestre seção 29 / solicitação de 23/12/2026 | Testado (snapshot atômico a cada 30 s, isolamento de sessões, recuperação após término abrupto; Windows e perda de energia não homologados) |
| RQ-RSC | Gerenciar recursos incorporados ao projeto | Prompt-mestre seção 29 / solicitação de 23/12/2026 | Testado (inventário de imagens/voz, exportação, substituição com dimensões iguais, limpeza de órfãos reversível, compartilhamento de origem) |

| RQ-UI | Interface profissional original, acessível e compacta | Prompt-mestre/interface; solicitação 23/12/2026 | Testado (tema, barra funcional, inspetor rolável, timeline compacta, tabela virtual; Windows e escalas DPI pendentes) |
| RQ-QA | Otimização e revisão de segurança | Prompt-mestre qualidade; solicitação 23/12/2026 | Parcial (medições Linux, Bandit e auditoria CVE executados; aviso Pillow residual, homologação Windows pendente) |

## Resumo quantitativo

Contagem derivada desta matriz na data de criação. Atualizar a cada etapa.

- Recursos registrados: ver `DEVELOPMENT_STATUS.md`, seção de métricas.
- O diagnóstico original está em AUDIT_2026-12-23.md; veja DEVELOPMENT_STATUS.md para a implementação atual. Não usar contagem de status como percentual comercial.

### Atualização do motor (0.1.1)
Os recursos de deformação e movimentos da malha 2D utilizam o novo caminho C++ sem mudança de contrato dos projetos. Preservação verificada por regressão e novos testes de paridade geométrica, alfa e composição; não constitui aprovação de fidelidade fotográfica nem altera a classificação de recursos ausentes.

### Interface Lua — estado separado da edição legada (0.2.0)

FP-001/007: novo fluxo de encaixe em três etapas, escala/rotação/posição por grupo, ajuste individual, espelhamento, zoom/pan e prévia. Testes automatizados de lógica e C ABI locais aprovados; smoke gráfico LÖVE em CI. Expressões, olhos/boca virtuais, reprodução WAV, edição manual de visemas/chaves e PNG implementados no novo caminho. Paridade ainda **parcial**: demais recursos da edição anterior preservados como código e metadados, não equivalem a funcionalidades completas no executável Lua. Lista de pendências em desktop/README.md.
