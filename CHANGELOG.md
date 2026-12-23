# Histórico de mudanças

## 0.1.1 — Núcleo facial C++17
- Deformação de vértices, proteção geométrica e rasterização RGBA nativas; referência Python mantida para desenvolvimento e testes.
- Menor custo de CPU por quadro, sem novas dependências de execução; interface e projetos compatíveis.
- CI compila e exige extensão nativa, instalador de avaliação inclui módulo compilado e smoke facial não neutro.

## 23/12/2026 — Interface, desempenho e revisão de segurança
- Tema desktop escuro próprio, barra funcional, inspetor compactado/rolável, timeline compactada com contraste e pausa sem timer, centralização do palco e preservação da extensão da prévia animada.
- Cache LRU de prévias preparadas (32 MiB/4 itens), cache decodificado de 128 MiB, estado dirty comparado sem serializar timeline, pintura limitada à área alterada e descarte de frames com mesma pose. Tabela de visemas virtual com editor sob demanda. Render de exportação não usa a prévia reduzida.
- Endurecimento de ZIP, imagem, PCM, FFmpeg e texto de interface; detalhes em SECURITY_REVIEW_2026-12-23.md. Sem dependência ou alteração de formato; limites de metadados/arquivo passam a ser verificados antes da leitura. Validação Windows e varredura de vulnerabilidades de dependências não realizadas.


## 23/12/2026 — Biblioteca, recursos e recuperação
- Biblioteca local de personagens configurados: guardar, buscar, visualizar, aplicar, renomear, excluir, importar e exportar pacotes .afchar autocontidos (origem, ajustes, máscara, rig e aparência; sem voz/timeline).
- Gerenciamento de imagens/voz, exportação original ou WAV montado, duplicação de camada com compartilhamento de bytes, substituição de origem de dimensões idênticas e remoção reversível de imagens sem uso.
- Cópias automáticas a cada 30 s de alterações aplicadas, em thread de trabalho; cópia manual também disponível. Gravação ZIP atômica com fsync, trava de sessão e oferta de recuperação na inicialização; restaura como projeto sem caminho. Salvamento explícito/descartar remove a cópia da sessão, nunca sobrescreve o original automaticamente.
- Sem nova dependência ou versão de .af2d; biblioteca e recuperação reutilizam o leitor v1–v8. Limites: 256 personagens na biblioteca, até 2048 camadas em novas operações de crescimento, um arquivo de recuperação concluído por sessão interrompida. Não homologa Windows, desligamento físico nem edições ainda não aplicadas em diálogos.


## 23/12/2026 — Direção Facial
- Trilha própria de atuações temporizadas, editor de intervalos e roteiro com tags em português, aliases em inglês, intensidade e fade.
- Alinhamento por palavras reconhecidas localmente (PT-BR); tempos explícitos e estimativa proporcional opcional, avisos para palavras omitidas. Não classifica emoção automaticamente.
- Treze presets 2D; movimento determinístico, proteção dos três parâmetros labiais, mesma pose no preview/exportação. Áudio e visemas permanecem intactos.
- Formato v8, undo/redo e remapeamento de marcações nas operações de clipes. Sem novas dependências. Roteiro reconstituído por marcações aplicadas, não transcrição completa.


## 23/12/2026 — Clipes independentes e exportação local
- Voz: anexar múltiplos WAV, mover, duplicar, dividir, recortar e remover por diálogo; banco de áudio PCM estéreo 48 kHz/16 bits e montagem com pausas, sem sobreposição. Visemas acompanham os intervalos; chaves de outras trilhas continuam no tempo absoluto.
- Clipes de movimento independentes da biblioteca, com posição, duração, intensidade, duplicação e remoção; chaves antigas preservadas.
- Formato 7 quando existem clipes, compatibilidade v1–v6.
- PNG do quadro atual, sequência RGBA e MP4 via FFmpeg externo H.264/AAC; dimensões, FPS, fundo, progresso/cancelamento e saída atômica. Exporta camada ativa com máscara, rig e ajustes.
- Limites: uma voz por instante, banco e timeline até 180 s, 256 clipes por tipo, um personagem por timeline; sem composição multicamada, arraste/velocidade de clipes ou pacote Windows nesta etapa.


## 23/12/2026 — Modos de comportamento, biblioteca e português guiado
- Falar reage à energia e aos ataques da voz e preserva visemas; Escutar reage sem sincronizar os lábios e não precisa do modelo de fala; Apenas Lip-sync desativa a camada automática, mantendo chaves manuais.
- Parâmetros: intensidade, limiar, suavização, piscar e intensidade por região. Perfil de voz e parâmetros persistidos em v6, leitura v1–v5.
- Sete expressões combináveis, com prévia no fitting e inserção de chaves; oito movimentos reutilizáveis com duração e intensidade.
- PT-BR: vocabulário guiado por roteiro opcional, normalização de ganho de voz baixa, ditongos separados e refinamento por fluxo espectral. Reanálise preserva chaves manuais. Resultados ainda aproximados, não alinhamento supervisionado.


## 23/12/2026 — PT-BR, gravação e timeline inicial
- Reconhecimento offline PT-BR via Vosk com pronúncia IPA e tempos intrapalavra estimados; EN-US preservado.
- Captura PCM através de QAudioSource; gravação de até 180 s; mensagens de erro e cancelamento.
- Timeline inferior com forma de onda, visemas editáveis, divisão e duração de segmentos, chaves de expressão/movimento, interpolação, intensidade, zoom, FPS, seek e reprodução.
- Projeto v5 incorpora WAV (SHA-256) e timeline, com undo/redo. v1–v4 continuam legíveis; gravação v2–v4 preservada sem timeline.
- Não homologado: fala natural PT-BR, microfone e saída de áudio no Windows, clipes múltiplos/independentes e exportação.


## 23/12/2026 — composição facial e bancada de lip-sync
- Composição 2D original de íris, pupila, esclera, pálpebras, cavidade oral, dentes/língua, recortados pela malha deformada; componentes opcionais para preservar a imagem original.
- Ajuste de cores/tamanhos; olhar independente; arredondamento/alargamento labial; aparência persistente v4.
- Reconhecimento fonético local PocketSphinx opcional; WAV mono/estéreo PCM, normalização a 16 kHz; visemas com timestamps, coarticulação, silêncio, correção manual e prévia por relógio do áudio.
- Limitações: modelo EN-US, sem validação PT-BR, edição de visemas temporária, sem exportação ou timeline integrada.
- Preservada leitura v1/v2/v3 e gravação na menor versão necessária. Testes de composição e lip-sync, incluindo fala sintetizada real.

## 23/12/2026 — recuperação e primeiro núcleo facial 2D
- Recuperado o histórico do ZIP etapa2 (2); auditoria em AUDIT_2026-12-23.md.
- Corrigido recorte interrompido pelo temporizador, erros de gravação, limites de leitura/gravação e de recursos, mapeamento de imagens inválidas.
- Fitting manual de 26 pontos com malha triangulada e âncoras de borda; prévia de movimentos, intensidade e interpolação suave no núcleo.
- Máscara não destrutiva com pincéis de ocultação/restauração, opacidade, tamanho, desfazer/refazer e comparação original; integração com pintura de camada e motor facial.
- .af2d v3 quando há rig/máscara; projetos sem os novos dados continuam v2; v1/v2 legíveis. Operações de configuração e máscara integram undo/redo.
- NumPy e SciPy adicionados para triangulação e matrizes afins. Sem 3D, serviço de rede ou Rust.
- 528 testes aprovados em Linux offscreen; ainda sem build Windows. As poses de teste não são animações e não são salvas como timeline.
Formato baseado em [Keep a Changelog](https://keepachangelog.com/pt-BR/1.1.0/).

## [Não lançado]

### Correções e robustez (2026-12-19)

- Projetos antigos com nomes de camada longos voltam a abrir. O limite de 200 caracteres vale só para ações novas, sem truncar nomes existentes.
- Ajustes seguidos no mesmo controle são agrupados por controle, não por camada, dentro de 0,8 s. Um desfazer não reverte mais brilho e opacidade juntos.
- Remover uma camada e desfazer devolve a camada e o recurso de imagem na posição original.
- Leitura do `.af2d` endurecida: entradas duplicadas, caminhos inseguros, entradas desconhecidas, arquivo criptografado, limites de JSON, ativos e número de entradas, imagens inválidas e recortes fora da imagem são recusados com mensagem. Nada é extraído do arquivo para o disco.
- Gravação atômica com arquivo temporário exclusivo. Falha no meio da gravação mantém o arquivo anterior.
- Ao abrir outro projeto com falha, o projeto atual é preservado.
- Limite de 64 milhões de pixels para a imagem final de uma camada (TD-013). Ajustes acima do limite são recusados com mensagem, antes de qualquer processamento, e arquivos salvos com esse excesso também são recusados na abertura. Renderização que esgota a memória vira erro de projeto, e não uma falha silenciosa.
- Desempenho medido: uma foto de 6000×4000 com rotação de 15° e escala de 150% (83 MP) levava 5,0 s e 1853 MB; agora é recusada. Um caso de 37 MP continua com o mesmo custo, 2,4 s e 900 MB.
- Ajuste recusado mostra aviso, e o painel volta ao valor real da camada.
- O palco mostra uma prévia de até 2048 pixels (TD-014). Com cache quente, um movimento de controle em uma imagem de 37 MP passou de 2,37 s para 0,52 s. A exportação ainda não existe, e a exibição "Tamanho real" mostra a prévia.
- Cache de imagens decodificadas com limite de 256 MB, descartado ao criar ou abrir projeto e ao remover uma imagem.
- Correção: o construtor do controlador descartava um cache vazio recebido, porque `DecodeCache` é falso quando vazio.
- Registro de erros em arquivo, em `~/.animaface2d/logs/erros.log`, com rotação em 1 MB (TD-015). Todas as falhas mostradas ao usuário são registradas, e exceções não tratadas também.
- Arraste de controle: a prévia é atualizada no máximo a cada 40 ms e mostra o valor final ao soltar (TD-016). Em um gesto de 60 eventos sobre uma imagem de 24 MP, o trabalho de renderização caiu de 14,6 s para 4,7 s. A renderização continua síncrona, então a interface ainda fica ocupada durante cada prévia.
- Erros de decodificação e de parâmetros do Pillow viram erro de projeto com mensagem, em vez de uma falha inesperada.
- Durante o arraste, o palco mostra um rascunho de 1024 px. A prévia final de 2048 px sai quando a mudança para ou o controle é solto (TD-016). Na mesma medição, o tempo de renderização durante o arraste caiu de 4,69 s para 2,42 s.

### Etapa 2: editor de imagens, em andamento (2026-12-19)

- Importação de PNG, JPEG, BMP e WebP pelo menu Arquivo (Ctrl+I), com validação de formato, tamanho e dimensões antes da decodificação.
- Orientação EXIF aplicada na importação.
- Formato `.af2d` versão 2: as imagens de origem ficam dentro do arquivo. Arquivos da versão 1 continuam abrindo.
- Ajustes não destrutivos: escala, rotação, espelho horizontal e vertical, brilho, contraste, saturação e opacidade. 
- Painel de ajustes (menu Exibir) ligado à camada ativa, com "Restaurar ajustes".
- Lista de camadas (painel Camadas) para escolher a camada ativa.
- Renomear e remover camadas, com desfazer e refazer.
- Recorte interativo: arraste uma área sobre a imagem original e aplique, cancele ou remova o recorte.
- Desfazer e refazer (Editar, Ctrl+Z e Ctrl+Shift+Z) para ajustes, recorte e importação. Mudanças seguidas em um mesmo controle viram um passo só.
- Palco com zoom pela roda do mouse e pelo menu Exibir (Aproximar, Afastar, Tamanho real, Ajustar à janela), arraste para deslocar e fundo em xadrez para transparência.
- Correção de teste: a regra de camadas proibia `app/` de importar `engine/`, mas `ARCHITECTURE.md` permite. O teste foi alinhado ao documento.
- Correção de documentação: o módulo `io.project` do mapa de módulos passa a ser `io.project_file`, como no código.
- 174 testes automatizados, todos aprovados no Linux.

### Etapa 1: fundação (2026-12-19)

- Projeto Python com `pyproject.toml`, código em `src/animaface2d` e testes em `tests/`.
- Modelo de projeto puro em `core/`.
- Formato `.af2d` versão 1: ZIP com `manifest.json` e `project.json`, gravação atômica e validação.
- Controlador de sessão com detecção de alterações não salvas.
- Janela principal com menus Arquivo (novo, abrir, salvar, salvar como, sair) e Projeto (renomear).
- Confirmação antes de descartar alterações.
- Teste de regra de dependências entre camadas.
- 46 testes automatizados, todos aprovados no Linux.

### Adicionado

- Documentação da Etapa 0: especificação, referência do CrazyTalk 8 (recorte 2D), matriz de equivalência, arquitetura, decisões técnicas, roteiro, estado, testes e avisos de terceiros.
- Repositório Git inicial.

### Não alterado

- Nenhum código de produto foi escrito.

### Pesquisa complementar (2026-12-19)

- Leitura do Content Manager, da voz (Sound Recorder, importação, texto para fala, Talking Scripts) e da máscara de fundo (Auto Mode e Manual Mode) no CT8.
- Leitura de dentes, lábios e olhos no CT7, e de modos do Face Puppet no CT7.
- Matriz de equivalência ampliada de 74 para 96 recursos.

### Pesquisa complementar, rodada 2 (2026-12-19)

- Leitura do painel Auto Motion Settings (Standard e Pro) e das partes controladas pelo Auto Motion no CT8.
- Leitura da timeline no CT7: trilhas, teclas, zoom, operações de clipe.
- Matriz de equivalência ampliada de 96 para 107 recursos. Time Offset, Ping-Pong e Blend Motion rebaixados para "Parcial", por não aparecerem no painel do CT8.

### Pesquisa complementar, rodada 3 (2026-12-19)

- Leitura da timeline no CT8: trilhas, chaves e intervalos. Substitui a leitura da versão CT7 como referência principal.
- Leitura do fundo por imagem e cor sólida no CT7.
- Identificado que a calibração de olhos, dentes e língua do CT8 é exclusiva da cabeça 3D.
- Matriz ampliada de 107 para 113 recursos.

### 23/12/2026 — preparação de distribuição
- Pipeline Windows Server 2022/2025, build x64 onedir, instalador sem administrador, smoke tests e inventário de licenças, dependências pinadas e verificação do modelo PT.
- Atualização do pin PocketSphinx 5.1.1 devido a CVE-2026-54559; revisão do aviso residual Pillow e análise Bandit.
- Alternativa eSpeak NG CLI local à biblioteca GPL de desenvolvimento; modelo PT padrão em pacote congelado. FFmpeg permanece externo.
- Correções identificadas na primeira CI Windows Server: liberação síncrona dos recursos de reprodução, encerramento seguro do encoder e fixture inglesa sem depender de Flite.

## 0.2.0 — Prévia da interface Lua (23/12/2026)
- C ABI standalone C++17 usada via LuaJIT FFI; sem Python no runtime Lua; adaptador legado mantido.
- Encaixe em três etapas, guias agrupadas, escala/rotação, ajuste fino, espelho, zoom/pan, histórico.
- Prévia facial, sete expressões, componentes virtuais básicos, projetos .af2d, WAV/gravador, chaves e visemas manuais, PNG.
- Novo workflow de smoke LÖVE e build portátil; não substitui integralmente 0.1.1. Pendências documentadas.
