# Decisões técnicas

## 23/12/2026 — TD — Prévias, interface e limites defensivos
A prévia usa cache LRU de 32 MiB/4 entradas por origem, máscara, recorte e resolução; reaproveita redução sem alterar ordem dos ajustes ou saída final. Cache RGBA de origem reduzido de 256 a 128 MiB, total nominal dos caches 160 MiB (não é teto de RSS do processo). Projetos grandes podem redecodificar origens que não cabem em cache. Comparação de dirty/checkpoint via modelos imutáveis, sem transformar toda timeline em dict a cada slider. Tabela de visemas QAbstractTableModel + delegate sob demanda, timer de reprodução ativado só ao tocar, mesma pose não é renderizada de novo, pintura do playhead limitada à região alterada. Identidade própria Qt/QSS compacta sem copiar aplicação externa. Arquivos ZIP verificados em descritor único com limites de tamanho/diretório e formatos gerados pelo próprio escritor; restrição defensiva de codecs e número de camadas, sem nova versão do projeto. FFmpeg local com entradas explicitamente WAV/rawvideo e protocolos permitidos. Ver SECURITY_REVIEW_2026-12-23.md e TESTING.md.


## 23/12/2026 — TD — Recursos locais e snapshots de recuperação
Pacote .afchar reutiliza o contêiner ZIP af2d, com exatamente uma imagem e uma camada com rig, sem timeline, validado antes de aplicar. Nome em metadados, arquivo por UUID, limite 256 e listagem sem decodificação de todas as imagens. Uma cópia importada recebe novos ids e compartilha origem idêntica já presente; duplicar camada também compartilha. Substituição cria novo id de recurso, mantém IDs de camadas e timeline, exige dimensões iguais e preserva referências, recorte, máscara e configuração facial. Comando de recursos reversível guarda estados imutáveis de bytes e metadados com o limite de histórico existente. Limite de crescimento para 2048 camadas, sem alterar a leitura de projetos antigos.
Dados locais em LOCALAPPDATA/AnimaFace2D (Windows) ou ~/.animaface2d; ANIMAFACE2D_DATA_DIR permite redirecionamento. Snapshot isolado a cada 30 segundos em um worker (sem copiar buffers imutáveis); gravação temporária, fsync e replace. UUID e QLockFile impedem recuperação/exclusão de sessões vivas; temporários abandonados só são removidos após obter a trava. A cópia anterior permanece se a atualização falha. Recuperação valida o arquivo, abre sem caminho e só remove a cópia antiga após outra durável. Salvamento normal e descarte aguardam worker e limpam o checkpoint. A decisão é não sobrescrever automaticamente o original, nem apagar automaticamente checkpoints concluídos de outras sessões. Sem garantia de recuperação do último instante, desligamento físico ou estados não confirmados de ferramentas. Sem nova dependência.


## 23/12/2026 — TD — Direção Facial
Trilha explícita, não destrutiva, sem dependências novas. Marcações ordenadas e sem sobreposição (512, máximo 180 s), com tag, intervalo, intensidade, fade, texto associado e origem do tempo. Reconhecimento local reutiliza a saída do Vosk, exclui tags do vocabulário, associa palavras pela ordem e deixa trechos não reconhecidos pendentes; estimar exige opt-in e nunca substitui intervalos reconhecidos. A trilha soma expressões e gestos via FacePose e protege abertura, arredondamento e largura labial durante fala/coarticulação; não altera áudio nem visemas. Escutar protege mandíbula; Apenas Lip-sync desativa movimento automático padrão mas permite direção explícita. Remapeamento de marcações associadas aos clipes, preservação dos intervalos nas lacunas e rejeição de conflitos. Formato v8 quando necessário. Não há classificação emocional, serviço externo ou cópia de interface.


## 23/12/2026 — TD — banco de voz v7 e exportação local
Clipes de voz guardam posição, origem e comprimento inteiros a 48 kHz; banco PCM 16-bit estéreo (mono duplicado, resample de outras taxas). Arquivo ZIP mantém único audio/voice.wav como banco autenticado por SHA-256; mix em memória produzido com silêncio entre clipes, sem sobreposição. Original v5/v6 não é convertido até primeira operação de voz. Divisão/recorte/duplicação não sobrescrevem dados fonte; undo/redo preserva versões anteriores; recortar só reduz intervalo, restaurar com undo. As correções de visemas acompanham edição da região, chaves independentes não são deslocadas. Limite 180 s tanto fonte acumulada quanto timeline (fontes removidas permanecem no banco); 256 clipes por tipo. Clipes de movimento são parametrizados a partir da biblioteca existente.

Exportação orquestrada em app/exporter.py para respeitar a arquitetura. Captura snapshot de camada ativa, render full-res da mesma malha, máscara/ajustes e encaixe proporcional em canvas até 4096 px. PNG/seq RGBA ou fundo sólido; MP4 sem alfa H.264/AAC com FFmpeg executável local, argumento seguro sem shell, quadros pipe RGB em i/FPS, áudio montado a partir de t=0, apad e duração de ceil(duração×FPS)/FPS. FFmpeg não é distribuído. Arquivos temporários no destino, substituição apenas no sucesso; pasta de sequência deve ser nova. Cancelamento por quadro. Não altera contratos de versões 1–6. Fonte: manual CT8 (painel de exportação) e FFmpeg formats rawvideo.


## 23/12/2026 — TD — controle de comportamento v6
Movimento automático é um envelope de RMS de áudio PCM a 20 Hz normalizado, persistido como níveis. Suavização e reações são determinísticas e independentes de FPS/saltos. Nenhuma inferência automática de emoção: expressões são escolhidas manualmente. Escutar ignora a trilha de voz labial e permite analisar sem modelo; para ativar fala sem fonemas, exige reanálise. Apenas Lip-sync desativa inclusive piscada automática (interpretação estrita do prompt, diferente do idle do CT8); chaves manuais permanecem. Formato 6 só quando necessário, com v5 preservada para timelines antigas e blend anterior.

PT-BR: roteiro opcional como vocabulário de Vosk dinâmico com UTF-8 e palavra desconhecida; não inventar palavras ausentes. Limites acústicos estimados pela mudança espectral próxima à proporção esperada (máximo 35 ms); não reivindicar forced alignment. [CT8 Auto Motions](https://manual.reallusion.com/CrazyTalk_8/ENU/Content/Resources/CT8/08_Animation/Auto_Motions.htm) confirma os três modos, sendo inspiração apenas de organização funcional.


## 23/12/2026 — TD — timeline v5 e reconhecimento PT-BR experimental
Decisão técnica: guardar a voz original em audio/voice.wav e metadados de timeline em project.json; hash SHA-256, validação de tamanho/PCM/duração, gravação atômica e formato mínimo compatível. Uma timeline por projeto nesta etapa; camada alvo com rig obrigatório. Chaves em segundos, FPS configurável 1–60 e interpolação via FacePose existente.

Reconhecimento PT-BR: Vosk 0.3.45 com modelo pequeno selecionado localmente, phonemizer 3.3.0 e espeakng-loader 0.2.4 como opção experimental. Tempo das palavras é observado no áudio; a divisão em fonemas é estimada. Não há fallback fictício. Não empacotar a opção GPL sem revisão da estratégia de licença. Captura via Qt QAudioSource int16, sem API externa. Player Qt fornece relógio. Limite de prévia de 512 px (não é benchmark desta versão).


## TD-019 — Composição vetorial 2D
**Status:** operacional em fitting e render. Contornos próprios interpolados pelos quatro pontos de cada olho/boca, recorte por alfa e componentes rasterizados sob demanda. Olhos e boca são opt-in; pose neutra conserva a origem quando desativados. A versão 4 do projeto protege os campos de aparência contra perda por leitores antigos. Não há reconstrução 3D. A aparência ainda exige calibragem em fotos e estilos variados; pálpebras usam aproximação 2D de cor local.

## TD-020 — Análise fonética offline inicial
**Status:** parcial, testada em WAV de inglês sintetizado. PocketSphinx 5.0.4 é opção instalável via extra lipsync; não substitui a avaliação de Rhubarb em TD-005. Modelo acústico en-us e LM fonético incluídos pelo pacote, sem API. A escolha foi motivada pela disponibilidade de wheel Python 3.12 neste ambiente e reconhecimento de fonemas demonstrado. Validação PT-BR e eventual modelagem local de outro idioma pendentes. Limites: WAV PCM 180 s/96 MB, mono/estéreo, 8–96 kHz. Segmentos são editáveis na bancada, ainda não persistentes.

## TD-017 — Primeira malha facial e fitting (23/12/2026)
**Status:** implementada como etapa inicial, qualidade visual e desempenho final pendentes. Mantém TD-004: Delaunay SciPy, matrizes NumPy, transformação afim Pillow (CPU). Usa triangulação não restrita com borda ancorada e limite de razão de área assinada 0,16–5; reduz intensidade por backoff, sem ocultar limitações. Não garante ausência de todos os artefatos. Coordenadas absolutas normalizadas na imagem original, reamostragem em RGBA premultiplicado, pose neutra preserva pixels. Rotação leva em conta a proporção da imagem. Fitting depende da configuração manual, 26 pontos sem autodetecção. TD-003 segue proposta; benchmark do núcleo em 512² adequado para prévia inicial, resolução maior e hardware real ainda precisam de avaliação.

## TD-018 — Máscara vetorial e formato v3
**Status:** implementação inicial testada. Traços normalizados com raio proporcional ao lado menor, opacidade e modo ocultar/restaurar; alfa original sempre preservado. Rasteriza por retângulo afetado com Pillow. Limite 256 traços e 512 pontos por traço. Pendentes: bordas suaves, auto máscara, cache e análise de custo agregado. Rig/máscara ficam na respectiva camada; .af2d v3 quando presentes, mantém v2 quando ausentes, leitor aceita v1/v2. A versão maior evita perda silenciosa de novos dados em builds anteriores.


Registro das decisões de arquitetura e tecnologia. Cada decisão tem status:

- **Proposta**: escolhida para a Etapa 0, sujeita a validação na etapa indicada.
- **Aceita**: validada por teste ou aprovação do responsável.
- **Substituída**: revogada, com referência à decisão que a substitui.

Nenhuma decisão aqui foi validada por execução de código. Todas dependem da etapa indicada.

---

## TD-001 — Linguagem: Python 3.12 ou superior

**Status:** Implementada na Etapa 1 (validada por testes em Python 3.13). Aprovação do responsável pendente. Validar desempenho com benchmark na Etapa 4.

**Decisão:** o núcleo do software será escrito em Python, com operações numéricas em NumPy e processamento de imagem em OpenCV ou Pillow.

**Motivos:**
- Ciclo de iteração curto, importante na fase de pesquisa e de ajuste de algoritmos de deformação.
- NumPy e SciPy executam o trabalho pesado em código compilado. O custo de Python fica no controle, não no cálculo por vértice.
- Ecossistema maduro para processamento de áudio, imagem e triangulação.
- Empacotamento para Windows sem exigir instalação de Python pelo usuário final (ver TD-008).

**Riscos:**
- Desempenho de laços por quadro. Mitigação: operações vetorizadas e cache de triangulação.
- Tamanho do executável final. Aceitável para desktop.

**Alternativas consideradas:**

| Alternativa | Vantagem | Desvantagem | Resultado |
|---|---|---|---|
| C++ com Qt | Desempenho máximo; Qt maduro | Ciclo de desenvolvimento mais longo; gestão de memória manual; compilação mais complexa para o time | Reserva. Reavaliar se o benchmark da Etapa 4 falhar |
| C# com WPF ou Avalonia | Bom desempenho; distribuição Windows simples | Ecossistema de visão computacional e áudio menos direto | Descartada por ora |
| JavaScript ou TypeScript com Electron | Interface rica | Consumo de memória alto; contradiz o requisito de baixo consumo | Descartada |
| Lua com LÖVE | Leve | Pouco suporte para interface desktop completa e para áudio e vídeo de alta qualidade | Descartada |
| Java | Maduro | Interface e empacotamento mais pesados que o necessário | Descartada |
| Rust | — | Proibido pelo prompt-mestre | Excluída |

## TD-002 — Interface gráfica: PySide6 (Qt for Python)

**Status:** Implementada na Etapa 1 (janela principal, menus e diálogos). Aprovação do responsável pendente.

**Decisão:** interface com PySide6. Painéis, menus, timeline e diálogos em widgets Qt.

**Motivos:**
- Widgets nativos para painéis acoplados, árvores, listas, menus e atalhos, todos necessários no escopo.
- Suporte a OpenGL pelo `QOpenGLWidget`, para o palco se o benchmark exigir.
- Multiplataforma, com foco inicial em Windows 10 ou superior.

**Licença:** a informação pública indica LGPL-3.0. O wheel instalado não traz arquivo de licença legível, e a leitura da página oficial de uso comercial não foi concluída. Confirmar antes de qualquer distribuição. Distribuição comercial exige atenção às condições da LGPL, como permitir a substituição da biblioteca. Consultar assessoria jurídica antes da distribuição.

**Alternativas:** PyQt6 (GPL ou licença comercial, mais restritivo para distribuição fechada), Dear PyGui e Kivy (menos adequados a painéis complexos).

## TD-003 — Renderização do palco

**Status:** Proposta, em duas fases.

- **Etapas 1 a 4:** renderização com `QPainter` e transformações afins. Simples, sem dependência de driver gráfico, adequada à validação da malha.
- **Etapa 4 em diante:** avaliar `QOpenGLWidget` com texturas e malha triangulada. A decisão final depende de benchmark medido, não de expectativa.

**Critério para migrar:** se o palco não atingir a taxa de reprodução alvo no hardware de referência (ver TESTING.md, seção de desempenho), migrar para OpenGL.

**Restrição:** a API gráfica renderiza apenas triângulos e texturas 2D (prompt-mestre, seção 3).

## TD-004 — Deformação da malha

**Status:** Proposta. Validar na Etapa 4.

**Decisão inicial:** triangulação Delaunay restrita aos pontos faciais (`scipy.spatial.Delaunay`, licença BSD-3), com deformação **afim por triângulo** (piecewise affine warp). Pesos de influência para vértices de contorno e de regiões sensíveis.

**Motivos:**
- Técnica simples e estável, com poucos artefatos quando a malha é bem formada.
- Implementação vetorizável.
- Permite validar o fluxo completo antes de trocar o algoritmo.

**Avaliação futura:** Moving Least Squares (MLS) e Thin Plate Splines (TPS) para deformações suaves, com comparação de artefatos em conjunto de imagens de teste. Só adotar se a comparação mostrar ganho.

**Riscos conhecidos e mitigação:**
- Triângulos invertidos: detecção por sinal do determinante, com correção ou bloqueio do movimento.
- Esticamento excessivo: limite de deformação por triângulo.
- Movimento do fundo: máscara de região facial.

## TD-005 — Sincronização labial: Rhubarb Lip Sync como ferramenta externa

**Status:** Proposta. Validar na Etapa 8. Licença a confirmar.

**Decisão:** usar o Rhubarb Lip Sync como processo externo, chamado por linha de comando, que recebe áudio e devolve eventos de boca. O acesso fica atrás de uma interface do projeto, de modo que outro motor possa substituí-lo.

**Motivos:**
- Análise de áudio offline, sem API paga e sem serviço de nuvem.
- Produz formas de boca discretas, adequadas a um sistema de visemas com edição manual.
- Implementado em C++, sem Rust.

**Verificações pendentes:**
- Licença do repositório atual (a leitura desta etapa não confirmou o texto da licença).
- Suporte a português brasileiro. Documentação lida não confirma. Se não houver suporte, avaliar alternativa de reconhecimento fonético offline.
- Conjunto de formas de saída e mapeamento para os visemas do projeto.

**Alternativa:** alinhamento forçado com um modelo de fonemas offline. Avaliar apenas se o Rhubarb não cobrir português.

## TD-006 — Formato de projeto: contêiner ZIP com JSON e recursos

**Status:** Implementada na Etapa 1, versão 1 do formato (`io/project_file.py`). Aprovação do responsável pendente. Migração entre versões ainda não existe; será criada quando houver a versão 2.

**Decisão:** o projeto é um arquivo `.af2d` (extensão provisória) que é um contêiner ZIP com:

- `manifest.json`: versão do formato, metadados e lista de recursos.
- `project.json`: estrutura do personagem, malha, parâmetros, timeline e configurações.
- Pasta `assets/`: imagens, máscaras e áudios originais.

**Motivos:**
- Formato aberto e inspecionável.
- Permite versionar e migrar o formato.
- Sem dependência de banco de dados. SQLite não foi adotado (prompt-mestre, seção 29).

**Compatibilidade:** toda mudança de formato precisa de migração documentada e teste de leitura de versões anteriores.

## TD-007 — Exportação: FFmpeg, com decisão de codec adiada

**Status:** Proposta. Decidir na Etapa 13.

**Decisão:** renderizar quadros pelo motor de animação e enviar para o FFmpeg como processo externo, para codificação de vídeo e mixagem de áudio.

**Ponto de atenção:** o FFmpeg é LGPL ou GPL dependendo da configuração de compilação. Alguns codecs, como o libx264, são GPL. Antes de distribuir um binário do FFmpeg, verificar qual build será usado e quais codecs estão incluídos. Pode ser necessário usar codificadores de licença compatível (por exemplo, OpenH264, BSD) ou depender de codificadores do sistema.

**Não incluir** binários de codec no repositório antes dessa verificação.

## TD-008 — Empacotamento para Windows: PyInstaller

**Status:** Proposta. Validar na Etapa 14.

**Decisão:** gerar executável com PyInstaller e uma pasta portátil. Instalador opcional, avaliado depois.

**Motivos:** o usuário final não precisa instalar Python nem ferramentas de desenvolvimento. Docker não é necessário.

**Licença:** o PyInstaller usa licença GPL com exceção para o bootloader, que permite distribuir o executável gerado sem que o código do autor fique sob GPL. Confirmar a exceção no pacote usado.

## TD-009 — Restrições fixas do projeto

**Status:** Aceita (vinda do prompt-mestre).

- Software exclusivamente 2D.
- Sem Rust.
- Sem Docker como requisito.
- Sem dependência obrigatória de serviço em nuvem ou de conexão com a internet.
- Sem geração de vídeo quadro a quadro por IA generativa como mecanismo principal.
- Áudio e sincronização labial funcionam offline.

## TD-010 — Avaliação de projetos existentes

**Status:** Proposta. Resultado da Etapa 0.

| Projeto | O que foi verificado | Problemas ou dúvidas | Decisão |
|---|---|---|---|
| **Rhubarb Lip Sync** (DanielSWolf) | Repositório existe; página de releases localizada por busca; implementado em C++ | Licença não confirmada na leitura; suporte a português não confirmado | **Candidato forte** para a Etapa 8 (TD-005) |
| **mesh-avatar-studio** (shinshin86) | Existe. Descrito por terceiros como ferramenta para rigging de avatares 2D; ligado ao Claude | Licença, linguagem e código não verificados; a página lida não é o repositório | **Investigar** o código-fonte e a licença. Não é dependência |
| **wireface** (wireface.dev) | Pacote npm `wireface` versão 1.1.5 existe; documentação 2D não foi acessível | Linguagem JavaScript; licença não lida; funcionalidade 2D não confirmada | **Investigar**. Não adotar sem ler a licença e a documentação 2D |
| **MakeItTalk** (yzhou359) | Repositório existe | Gera quadros de vídeo por rede neural a partir de uma imagem. Conflita com a restrição de não usar IA generativa como mecanismo principal. Exige modelos pré-treinados; GPU recomendada (a confirmar) | **Descartado** para o núcleo. Mantido como referência acadêmica |
| **formavatar** (nodemode-dev) | Busca não localizou o repositório | URL não pôde ser aberta nesta etapa | **Não verificado**. Pedir confirmação do link |
| **face_animate_2d_3d** (eren23) | Busca não localizou o repositório | Pelo nome, contém componente 3D | **Não verificado**. Prioridade baixa |

**Observação:** as URLs diretas dos repositórios foram bloqueadas pelo ambiente de pesquisa. As verificações acima dependem de busca. A verificação completa de licença, linguagem, manutenção e qualidade precisa ser feita com acesso direto aos repositórios antes de qualquer adoção.

**Critério de decisão:** nenhum projeto existente é dependência aprovada. Qualquer reaproveitamento exige: licença compatível com distribuição, ausência de Rust obrigatório, ausência de componente 3D no caminho crítico e funcionamento offline.

---

## TD-011 — Leitura e transformação de imagens: Pillow

**Decisão:** usar Pillow (`Pillow>=10`) para decodificar PNG, JPEG, BMP e WebP e para aplicar os ajustes (`engine/image_source.py` e `engine/adjustments.py`).

**Justificativa:** biblioteca madura, sem serviço externo nem assinatura, sem Rust (TD-009), com recorte, rotação, escala e ajuste de cor prontos. Cobre os formatos da Etapa 2.

**Ordem dos ajustes, fixada no contrato:** recorte, espelho, rotação, escala, brilho/contraste/saturação, transparência. A ordem muda o resultado, por isso está em teste.

**Limites próprios do projeto:** 64 MB por imagem, 8192 pixels por lado, 40 milhões de pixels no total. As dimensões são conferidas antes da decodificação, para recusar imagens grandes sem carregá-las.

**Orientação EXIF:** aplicada na importação. Fotos de celular costumam trazer a rotação no metadado, e não nos pixels.

**Divergência com o CT8:** WebP é aceito, mas não consta na lista de formatos do CT8 (FP-013). TGA e GIF, que o CT8 lista, ainda não são aceitos (FP-002).

**Licença:** Pillow usa a licença HPND, com texto no `LICENSE` do wheel. O wheel traz bibliotecas nativas com licenças próprias. Ver `THIRD_PARTY_NOTICES.md`.

**Alternativas:** OpenCV (maior, com mais dependências do que esta etapa usa); libvips (binding mais complexo no Windows).

**Status:** implementada na Etapa 2. Aprovação pendente.

## TD-012 — Formato de projeto v2: imagens dentro do arquivo

**Decisão:** o `.af2d` versão 2 guarda cada imagem de origem em `assets/<id>.<ext>`, sem recompressão, e os metadados em `project.json` (listas `assets` e `layers`). Arquivos da versão 1 são lidos e passam a ser gravados como versão 2 no próximo salvamento. Versões mais novas que a suportada são recusadas com mensagem.

**Justificativa:** o projeto precisa abrir em outra máquina sem depender de caminhos externos. Se a imagem ficasse só referenciada, mover o original quebraria o projeto.

**Consequência:** projetos com muitas imagens grandes ficam grandes. Imagens já compactadas (PNG, JPEG, WebP) são guardadas sem nova compactação.

**Validação na leitura:** cada imagem listada precisa existir no arquivo e ter tamanho dentro do limite. Camadas só podem apontar para imagens existentes. Identificadores repetidos são recusados.

**Atualiza:** TD-006. O formato continua sendo ZIP com JSON e recursos.

**Status:** implementada na Etapa 2. Aprovação pendente.

## TD-013 — Limite de pixels da imagem final

**Decisão (proposta):** a imagem final de uma camada, depois de recorte, rotação e escala, não pode passar de 64 milhões de pixels (`MAX_OUTPUT_PIXELS`). O tamanho é calculado antes de qualquer pixel ser processado (`core/image_adjustments.py`, `planned_size`). Um ajuste que ultrapassa o limite é recusado com mensagem, sem alterar o projeto nem entrar no histórico. Um arquivo salvo com ajustes acima do limite também é recusado na abertura.

**Justificativa:** medição de linha de base (ver `TESTING.md`, seção Desempenho): uma foto de 6000×4000 com rotação de 15° e escala de 150% gerou 83,3 milhões de pixels, levou 5,0 s e ocupou 1853 MB de memória de pico. Com um buffer RGBA de 4 bytes por pixel, 64 milhões de pixels são cerca de 256 MB por buffer. O valor é uma proposta: foi escolhido para uma máquina de 8 GB com 2 CPUs e precisa ser revisto com medições em outras máquinas.

**Consequência:** combinações que antes eram aceitas agora são recusadas. O usuário perde, por exemplo, escala de 150% com rotação em uma foto de 24 MP. A alternativa de renderizar uma prévia reduzida, com a exportação em resolução total, ainda não foi implementada e continua pendente.

**Validação do planejamento:** a expansão da rotação é um limite superior, porque o Pillow calcula `ceil(máx) − floor(mín)`. Os testes comparam o planejado com a saída real de `apply_adjustments` em 267 combinações e exigem que o planejado nunca seja menor que o real. A maior sobra medida foi de 4 pixels, no caso de escala 400%.

**Status:** implementada na Etapa 2 (desempenho, parte do §4 do pedido de finalização). Aprovação pendente. O limite só pode mudar com nova medição registrada em `TESTING.md`.

## TD-014 — Prévia reduzida e cache de imagens decodificadas

**Decisão (proposta):** o palco mostra uma prévia com no máximo 2048 pixels no maior lado (`PREVIEW_MAX_SIDE`). O recorte é feito em resolução total, usando as coordenadas da imagem original, e só depois a imagem é reduzida. A redução usa fator inteiro com média de caixa seguido de LANCZOS. A exportação continua usando a renderização completa. As imagens decodificadas ficam em um cache de até 256 MB (`engine/image_cache.py`), com descarte do menos usado recentemente, e são descartadas ao criar ou abrir um projeto e ao remover uma imagem.

**Justificativa:** medido em `TESTING.md` (seção Prévia e cache): com a renderização completa, cada movimento de controle custava 2,37 s em uma imagem de 37 MP. Com a prévia e o cache quente, custa 0,52 s. A decodificação de 24 MP é a parte que o cache elimina. A redução direta de 24 MP para 2048 pixels com LANCZOS custava 0,34 s por chamada, e a redução por fator inteiro antes dela reduz esse tempo para 0,08 s.

**Consequência:** a prévia não tem a qualidade da exportação. O item "Tamanho real" do menu Exibir mostra a prévia, e não a resolução original, até que a exportação exista. Uma visão em resolução total não está disponível nesta versão. Os limites de TD-013 continuam valendo: um ajuste acima de 64 MP ainda é recusado antes de aparecer no palco, mesmo que a prévia coubesse. A revisão desse ponto depende de decidir como a exportação vai tratar esses casos.

**Validação:** a prévia é comparada com a renderização completa quando a imagem já cabe em `max_side` (pixel a pixel, sem diferença). O recorte é verificado com cores distintas em cada metade da imagem. O cache é verificado quanto a limite de memória, ordem de descarte e invalidação, e a invalidação foi confirmada por mutação: sem ela, um teste falha.

**Status:** implementada na Etapa 2 (desempenho, §4 do pedido de finalização). Aprovação pendente.

## TD-015 — Registro de erros em arquivo

**Decisão (proposta):** falhas são gravadas em `erros.log` na pasta `~/.animaface2d/logs` (ou na pasta indicada em `ANIMAFACE2D_LOG_DIR`). Cada bloco traz data, contexto, tipo, mensagem e rastreamento. Quando o arquivo passa de 1 MB, o conteúdo anterior vai para `erros.log.1`, e só essas duas versões são mantidas. Exceções não tratadas passam pelo gancho `sys.excepthook` e são gravadas antes do tratamento padrão. Se o arquivo não puder ser gravado, a falha vai para o stderr.

**Justificativa:** AGENTS.md, regra 13, exige que exceções sejam registradas no registro de erros do projeto e que nada seja escondido. Antes desta decisão, quatro falhas iam só para o stderr, e as demais apareciam ao usuário sem registro. O registro fica fora do projeto, para que um arquivo com problema não carregue dados de diagnóstico, e para não acrescentar arquivos ao projeto gravado.

**Consequência:** o registro pode conter caminhos de arquivos do usuário, porque o erro costuma citá-los. Ele fica só na máquina do usuário e nunca é enviado. Não há envio automático de relatórios, e o aplicativo continua funcionando offline.

**Validação:** o formato, a criação de pasta, a ordem das entradas, a rotação, a falha de gravação, o gancho de exceções inesperadas e o registro de uma recusa da interface são testados em `tests/test_error_log.py`. A ligação da interface foi confirmada por mutação: sem o registro em `_report`, um teste falha.

**Status:** implementada na Etapa 2 (fundação, item pendente da Etapa 1 no ROADMAP). Aprovação pendente.

## TD-016 — Atualização do palco durante o arraste

**Decisão (proposta):** o modelo de ajustes muda a cada evento do controle, mas a prévia do palco é agendada por um temporizador de uma só vez, com intervalo de 40 ms (`PREVIEW_INTERVAL_MS`). Ela usa sempre os valores mais recentes. Soltar o controle fecha o passo do histórico e mostra o valor final na hora.

**Justificativa:** medido em `TESTING.md` (seção Arraste de controle). Antes, cada evento renderizava a prévia: 60 eventos geraram 60 renderizações, 14,6 s de trabalho e 15,9 s de arraste para um gesto de cerca de 1 s. Com o agendamento, são 20 renderizações, 4,7 s e 5,7 s.

**Limitação registrada:** a renderização continua síncrona, na thread da interface. Cada prévia bloqueia a interface por cerca de 0,23 s em uma imagem de 24 MP. O agendamento reduz o número de renderizações, mas não elimina o bloqueio. As opções são uma prévia rascunho de 1024 px durante o arraste, com a prévia completa ao soltar, ou renderizar em uma thread de trabalho. Nenhuma das duas foi implementada.

**Status:** implementada na Etapa 2 (desempenho, §4). Aprovação pendente. O intervalo deve ser revisto com medições na máquina do usuário.

**Atualização (2026-12-20):** durante o arraste, o palco mostra um rascunho de 1024 px, e não a prévia de 2048 px. A prévia final sai quando a mudança para por `PREVIEW_SETTLE_MS` (150 ms) ou quando o controle é solto. O intervalo de acomodação é necessário porque mudanças que não passam por arraste, como espelho e restaurar, não emitem o sinal de soltar. Motivo e dados: no mesmo script de arraste (60 eventos, 6000×4000), a versão anterior fez 20 renderizações de 2048 px, com 4,69 s de renderização e 5,68 s de arraste. O rascunho fez 21 renderizações com 2,42 s e 3,11 s. A interface continua bloqueada durante cada rascunho, de cerca de 0,1 s, então a fluidez completa ainda depende da thread de trabalho.

## Decisões em aberto

| Tema | Quando decidir | Dependência |
|---|---|---|
| Nome definitivo do software | Fase B, após aprovação | Responsável pelo projeto |
| Licença do projeto (LICENSE) | Antes da primeira distribuição | Responsável e assessoria jurídica |
| Suporte a português brasileiro no lip sync | Etapa 8 | Teste com áudio real |
| Migração para OpenGL | Etapa 4 | Benchmark |
| Codec de vídeo final | Etapa 13 | Verificação de licença do FFmpeg |

### TD — Distribuição Windows de avaliação (23/12/2026)
Escolhido PyInstaller onedir (DLLs Qt separadas, sem UPX) e Inno Setup por usuário, para Windows x64 >= build 19041. Não é licença autoral nem homologação comercial. Dependências de build isoladas, modelo PT oficial com SHA-256, eSpeak/FFmpeg externos. Mantido o caminho de desenvolvimento PT existente. CI Windows Server 2022/2025 não equivale a Windows 10/11; teste manual obrigatório conforme WINDOWS_DISTRIBUTION.md.

## 0.1.1 — C++17 no caminho crítico facial
Migração incremental, sem duplicar editor/timeline ou trocar o formato de projetos. CPython C API, sem biblioteca de ligação adicional; MSVC no Windows e GCC/Clang nas outras plataformas. A referência Python serve como oráculo de geometria e renderização. A amostragem nova não promete igualdade pixel a pixel nas bordas. Não há dependência de GPU, 3D, Rust ou serviços externos.

## TD — migração aprovada pelo responsável (0.2.0)

Lua/LÖVE 11.5 para a interface nova, C++17 via LuaJIT FFI para a geometria e rasterizador. Sem Python no executável novo. Preservar o código 0.1.1 e seus testes até validar paridade, evitando exclusão destrutiva. Encaixe em três passos e transformações por região sobre a imagem original; sem copiar interface ou conteúdo proprietário. Native Windows dialogs, leitura UTF-8 e gravação atômica. Sem dependência de execução online.
