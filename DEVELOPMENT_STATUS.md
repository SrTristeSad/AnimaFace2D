# Estado do desenvolvimento

## 23/12/2026 — Acabamento da interface e otimização
Tema próprio com barra de ferramentas, palco, painéis compactos e timeline, inspecionado no Qt offscreen em 960×600 e 1280×800. Tabela virtual de visemas e cache de prévia reduzem custos em projetos grandes. Medição de arraste 24 MP: renderizações de prévia somaram 4,276 → 0,316 s; bancada 4000 visemas: pico RSS 342,32 → 182,54 MiB. Motor de deformação isolado continua aproximadamente na mesma faixa de FPS (512/1024), não há promessa de ganho nessa operação. Revisão de segurança local e correções registradas em SECURITY_REVIEW_2026-12-23.md. Não é certificação de segurança, nem homologação Windows/DPI, voz natural ou distribuição comercial; teste prolongado e instalador permanecem pendentes.


## 23/12/2026 — Biblioteca de personagens, recursos e recuperação
Biblioteca local com pacotes portáteis .afchar, buscas e prévia da camada, guarda rig, aparência, máscara e ajustes de um personagem; voz e animação permanecem no projeto. Recursos incorporados podem ser inventariados e exportados, fontes de mesma dimensão substituídas para todas as referências, camadas duplicadas sem duplicar o original e órfãos removidos com undo/redo. Autosave em cópia separada a cada 30 s, sem sobrescrever projeto original ou marcar a sessão como salva. Recuperação de sessões interrompidas abre documento não salvo, preservando áudio, clipes e Direção Facial, e permite excluir cópias. Testes reais de término abrupto do processo antes/depois da troca atômica em Linux. Sem migração de projeto, dependências adicionais ou serviço externo. Pendente: homologação Windows 10/11, teste de falta de energia e desempenho em projetos grandes; edição ainda não aplicada em diálogo e histórico de undo não são recuperados. Categorias de conteúdo além de personagens não foram acrescentadas.


## 23/12/2026 — Direção Facial
Implementada trilha específica, edição de intervalos, roteiro com tags, 13 atuações, sincronização pelos tempos reconhecidos PT-BR e alternativa explícita/estimada. Composição usa FacePose e preserva parâmetros labiais durante fala. Exportação e preview compartilham a pose. Formato v8 e histórico preservam as marcações; v1–v7 continuam legíveis. Testes automatizados em Linux/Qt offscreen, com amostra sintetizada PT-BR e FFmpeg reais; sem homologação artística, fala natural, Windows ou microfone físico. Não altera o áudio, não detecta emoções por voz e não sintetiza risadas. Roteiro persistido por marcações aplicadas, não texto integral. Demais pendências comerciais não mudam.


## 23/12/2026 — Timeline de clipes e exportação
Clipes de voz e movimento independentes, edição por diálogo e histórico undo/redo; banco PCM compartilhado e mix de reprodução/exportação. Formato v7. PNG, sequência PNG e MP4 foram executados; FFprobe verificou codecs, quadros e duração; áudio do MP4 decodificado e verificado em clipes separados por silêncio. Exportação usa personagem ativo, resolução configurável até 4096 e FPS 1–60. Pendentes: composição multicamada, drag de clipes/velocidade, mais formatos, salvamento automático/recuperação/gestão dos recursos, testes em Windows e fala natural, instalador. Não é homologação comercial.


## 23/12/2026 — Evolução dos comportamentos e biblioteca
Três modos implementados, parâmetros automáticos persistentes, trilha de atividade, sete expressões e oito movimentos. Os recursos novos reutilizam FacePose e malha triangular existentes. Roteiro opcional melhora reconhecimento PT-BR em teste de uma frase sintetizada, sem garantir precisão em fala natural. Restam calibração ampla, perfil com transcrição/alinhamento fonético mais preciso, clipes independentes, exportação, pacote Windows e homologação física. Dependências GPL opcionais continuam em avaliação antes de distribuição comercial.


## 23/12/2026 — PT-BR, microfone e timeline (incremento)
Implementadas as primeiras trilhas não destrutivas com um personagem e uma voz WAV por projeto, persistência v5, edição das chaves e prévia. PT-BR roda localmente com modelo selecionado; teste de áudio sintético reconheceu apenas parte da frase. Gravação PCM implementada, mas nenhum microfone físico foi homologado. Faltam alinhamento fonético por áudio, validação com fala natural, modos Falar/Escutar e movimentos automáticos, múltiplos clipes, exportação e Windows. A dependência fonemizadora GPL é opcional para desenvolvimento: revisar antes de empacotar comercialmente.


## Continuação de 23/12/2026 — composição e primeiros visemas
A composição facial básica está operacional: olhos e boca virtuais ativáveis separadamente, cores individuais da íris, esclera/pupila, tamanhos, olhar horizontal/vertical por olho, pálpebras com máscara e fechamento, cavidade oral e dentes/língua configuráveis. As formas vetoriais originais são recortadas pelos pontos deformados, não por substituição de sprites preexistentes. O rig novo salva aparência em formato v4; v1–v3 continuam legíveis.

Etapas 7/8 iniciadas em paralelo por pedido do responsável: análise de WAV PCM local com PocketSphinx 5.0.4, modelo EN-US, 11 formas de visema contando repouso, fonemas com timestamps, coarticulação suave, pausas, tabela corrigível e bancada com reprodução Qt Multimedia. A análise roda em QThread; a trilha é temporária nesta bancada, ainda não integrada ao projeto/timeline. Não promete precisão em português, nem substitui validação com falantes reais. Sem microfone, MP3 ou modos Talk/Listen automáticos ainda.

Próximo: aprimorar fitting e composição em fotos/anime, testar português com motor/modelo adequado, persistir o áudio e os visemas na timeline, áudio/microfone e expressões/auto motion. Windows e distribuição continuam pendentes.

## Atualização de 23/12/2026 (prevalece sobre histórico abaixo)
- **Etapa 2:** editor de imagens preservado e corrigido; máscara manual funcional, persistida e reversível. Pendente suavidade de borda, modo automático e integração otimizada para imagens enormes.
- **Etapas 3 e 4, iniciadas em conjunto:** fitting manual e malha 2D funcional, 26 landmarks + 8 âncoras, Delaunay com 58 triângulos no guia padrão. Preview separado da origem; sliders reais de mandíbula, sorriso/tristeza, sobrancelhas, pálpebras esquerda/direita, virada e inclinação aparente. Intensidade e interpolação smoothstep no núcleo. Sem detecção automática, fitting detalhado, restrições anatômicas ou composição virtual dos olhos/boca. A deformação ainda estica a textura da boca: não é lip-sync.
- Projeto criado/aberto/salvo e histórico integrado; formato v3 com máscara ou rig, demais projetos permanecem v2.
- 528 aprovados, 1 aviso externo. Benchmark do motor isolado: 512² ~43,43 fps, RSS 60,2 MiB; 768² ~19,62 fps, 67,62 MiB. Não é benchmark do aplicativo inteiro nem do Windows.
- **Próxima etapa:** composição facial (olhos e boca com camadas e máscaras próprias), depois áudio/visemas, expressões completas, timeline, biblioteca, exportação, recuperação automática e build.
- Estado comercial: não pronto; ver AUDIT_2026-12-23.md para diagnóstico inicial e TESTING.md para medições.

Data de atualização: 2026-12-19.

## Etapa atual

**Etapa 2 — Editor de imagens.** Estado: **em andamento**. Já funciona: importar PNG, JPEG, BMP e WebP; guardar a imagem dentro do projeto; ajustar a camada com o painel (escala, rotação, espelho, brilho, contraste, saturação e opacidade); ver o resultado no palco com zoom e deslocamento.

Ainda não fecha a etapa, por um motivo:
- **Máscaras** dependem de decisão pendente sobre armazenamento (ver `ARCHITECTURE.md`).

**Etapa 1 — Fundação.** Estado: **concluída com pendências**. Itens da seção 34 do prompt-mestre ainda faltando estão em `ROADMAP.md`.

**Etapa 0 — Pesquisa e preparação.** Estado: **concluída com pendências**. A pesquisa do CT8 segue incompleta nos pontos listados em `CRAZYTALK_REFERENCE.md`, seção 5.

## O que foi feito

### Etapa 2 (em andamento)
- [x] Importação de PNG, JPEG, BMP e WebP pelo menu Arquivo (Ctrl+I). Formato, tamanho e dimensões são validados antes da decodificação.
- [x] Orientação EXIF aplicada na importação (fotos de celular).
- [x] Imagem de origem guardada dentro do projeto, no formato v2. O original não é alterado.
- [x] Ajustes não destrutivos no modelo (`core/image_adjustments.py`), no motor (`engine/adjustments.py`) e no controlador.
- [x] Painel de ajustes (menu Exibir): escala, rotação, espelho horizontal e vertical, brilho, contraste, saturação e opacidade, com "Restaurar ajustes".
- [x] Palco com zoom pela roda do mouse e pelo menu Exibir (Aproximar, Afastar, Tamanho real, Ajustar à janela), arraste para deslocar e fundo em xadrez para mostrar transparência.
- [x] Recorte interativo: Recortar..., arrastar uma área sobre a imagem original, Aplicar ou Cancelar, Remover recorte. Os controles de ajuste ficam bloqueados enquanto o recorte está aberto.
- [x] Desfazer e refazer (Editar, Ctrl+Z e Ctrl+Shift+Z) para ajustes, recorte e importação. Mudanças seguidas em um mesmo controle viram um passo só.
- [x] Lista de camadas (painel Camadas, à esquerda). Escolher uma camada mostra a imagem dela e o painel de ajustes com os valores dela.
- [x] Renomear e remover camadas, pelos botões do painel Camadas. As duas ações são desfazíveis.
- [x] Projetos da versão 1 continuam abrindo e são gravados como versão 2 no próximo salvamento.
- [x] 231 testes automatizados, todos aprovados (`TESTING.md`).
- [x] Leitura defensiva do `.af2d`: entradas duplicadas, caminhos inseguros, entradas desconhecidas, arquivo criptografado, JSON e ativos acima do limite, imagem inválida, dimensões declaradas divergentes e recorte fora da imagem. Um projeto que falha ao abrir não é alterado.
- [x] Gravação atômica: arquivo temporário exclusivo, sem apagar `.tmp` preexistente e sem sobras após falha.
- [x] Limite de 64 milhões de pixels para a imagem final (TD-013, proposta). Planejado antes do processamento; recusado no controlador, na abertura e no motor. Medido em `TESTING.md`.
- [x] Erro de memória e de imagem grande demais na renderização viram erro de projeto, com mensagem.
- [x] Cache de imagens decodificadas com limite de memória (256 MB, TD-014), descartado ao criar, abrir ou remover imagem.
- [x] Prévia do palco limitada a 2048 pixels (TD-014). Medida em `TESTING.md`.
- [x] Atualização do palco agendada durante o arraste (TD-016, 40 ms), com valor final ao soltar. Medida em `TESTING.md`.
- [x] Erros de decodificação e de parâmetros do Pillow viram erro de projeto.
- [ ] Pendente (§4): exportação em resolução total (ainda não existe; a prévia não substitui a exportação).
- [x] Rascunho de 1024 px durante o arraste, com prévia final de 2048 px ao acomodar ou soltar (TD-016). Medido em `TESTING.md`.
- [ ] Pendente (§4): a renderização ainda é síncrona, na thread da interface. Cada rascunho bloqueia por cerca de 0,1 s e a prévia final por cerca de 0,23 s em 24 MP. A fluidez completa depende de uma thread de trabalho (decisão pendente, ver TD-016).
- [x] Registro de erros em arquivo (TD-015): falhas da interface e exceções não tratadas vão para `erros.log`. Cumpre a regra 13 do AGENTS.md.
- [ ] Limitação conhecida: "Tamanho real" no menu Exibir mostra a prévia de 2048 pixels, não a resolução original, até a exportação existir.

### Etapa 1
- [x] Projeto Python com `pyproject.toml`, `src/` e `tests/`.
- [x] Modelo de dados puro (`core/`), sem dependência de interface nem de arquivos.
- [x] Formato de projeto `.af2d`, gravação atômica e validação (`io/project_file.py`).
- [x] Controlador de sessão com detecção de alterações não salvas (`app/controller.py`).
- [x] Janela principal com menus Arquivo e Projeto, confirmação antes de descartar alterações e ponto de entrada `python -m animaface2d`.
- [x] Teste de regra de dependências entre camadas (`tests/test_architecture.py`), verificado por mutação.

### Etapa 0
- [x] Documentação obrigatória, referência do CT8 (recorte 2D), matriz de equivalência, arquitetura, decisões técnicas e roteiro.
- [x] Pesquisa complementar nas rodadas 2 e 3: Auto Motion, timeline, Content Manager, voz, máscara, fundo.

## O que não foi feito

### Etapa 2
- [ ] Editor de máscaras (pincel, borracha, suavidade, opacidade). Depende da decisão de armazenamento.
- [ ] Formatos TGA e GIF (listados no CT8, FP-002).
- [ ] Canal alfa predefinido na importação (FP-016) e PNG sem camada de fundo (FP-017).
- [ ] Desempenho: não medido. A imagem é recalculada a cada alteração de controle, sem cache.

### Etapa 1 (faltando no critério completo da seção 34)
- [ ] Organização inicial dos painéis. Hoje há o palco e um painel de ajustes.
- [ ] Sistema de recursos (biblioteca de arquivos).
- [ ] Configuração de build para Windows (PyInstaller). Fica para a Etapa 14.
- [ ] Salvamento automático e recuperação de falhas.
- [ ] Lista de projetos recentes.
- [ ] Registro de erros em arquivo.
- [ ] Desfazer e refazer para as ações de projeto (novo, abrir, renomear projeto). Hoje o histórico cobre ajustes, recorte, importação, renomear e remover camadas.

### Etapa 0 (pesquisa)
- [ ] Páginas do CT8 para Mouth Settings, Teeth Settings, Lips Settings, VividEye, Background Settings e Image Settings. A busca só retornou páginas do CT7 e anteriores.
- [ ] PDF oficial do manual e sumário completo (`Default.htm`). Não foram localizados pela busca.
- [ ] Scene Manager e Blending Motion Clip (CT8).
- [ ] Texto para fala no CT8 (motor, vozes, velocidade, tom).
- [ ] Sensibilidade e suavização do Face Puppet (não encontradas em nenhuma versão lida).
- [ ] Vídeos oficiais, tutoriais e artigos acadêmicos.
- [ ] Verificação direta dos repositórios candidatos (licença, linguagem, manutenção). Os links diretos foram bloqueados pelo ambiente de pesquisa.
- [ ] Confirmação da licença do Rhubarb Lip Sync (ver `THIRD_PARTY_NOTICES.md`).
- [ ] Teste de suporte do Rhubarb ao português brasileiro.
- [ ] Ajustes de imagem (rotação, escala, cor, transparência) não foram localizados no manual do CT8. As linhas FP-146 a FP-151 vêm do prompt-mestre.

### Decisões do responsável
- [ ] Aprovação de TD-001 (Python), TD-002 (PySide6), TD-006 (formato de projeto), TD-011 (Pillow) e TD-012 (formato v2 com imagens dentro do arquivo). Estão implementadas e testadas, mas sem aprovação formal.
- [ ] Decisão sobre o armazenamento de máscaras (raster ou vetorial). Bloqueia o editor de máscaras.
- [ ] Definição da edição de referência (Standard ou Pro).
- [ ] Definição da aplicabilidade de FP-101 (MOV para composição, Mac). Hoje está "não definido para o alvo Windows".
- [ ] Definição da licença do projeto (`LICENSE`).
- [ ] Nome definitivo (Fase B).
- [ ] Confirmação das licenças da Pillow e das bibliotecas nativas que ela traz (`THIRD_PARTY_NOTICES.md`).

## Métricas

### Testes automatizados

Total: **174**, aprovados: **174**, reprovados: **0**.

| Arquivo | Testes |
|---|---|
| `tests/test_adjustments_panel.py` | 12 |
| `tests/test_app_controller.py` | 8 |
| `tests/test_architecture.py` | 3 |
| `tests/test_crop.py` | 14 |
| `tests/test_image_pipeline.py` | 34 |
| `tests/test_layer_edits.py` | 17 |
| `tests/test_layers.py` | 7 |
| `tests/test_main_window.py` | 11 |
| `tests/test_project_assets.py` | 19 |
| `tests/test_project_file.py` | 13 |
| `tests/test_project_model.py` | 11 |
| `tests/test_stage.py` | 15 |
| `tests/test_undo.py` | 10 |

- Cobertura de linhas: não medida. Não há ferramenta de cobertura configurada.
- Ambiente: Linux, Python 3.13.18, PySide6 6.12.1, Pillow 13.0.0, pytest 9.2.0. Qt em modo offscreen. Não testado em Windows.
- Verificação visual: o palco e o painel foram renderizados em imagem e inspecionados. Não foi feita verificação visual em Windows nem com telas de resolução diferente.

### Matriz de equivalência do CT8

Derivadas de `FEATURE_PARITY.md`.

Total de recursos registrados: **119** (FP-001 a FP-151), mais **12** requisitos adicionais (RQ-001 a RQ-007, RQ-DF, RQ-REC, RQ-RSC, RQ-UI, RQ-QA). Aplicáveis ao 2D: **110** com aplicabilidade "Sim"; **1** indefinido (FP-101, MOV para Mac).

| Estado de documentação | Quantidade |
|---|---|
| Confirmado no CT8 (4 com ressalva: só por nome, menção, método ou lista possivelmente incompleta) | 64 |
| Confirmado no CT7 (a confirmar no CT8) | 13 |
| Parcial | 14 |
| Não confirmado (citado pelo prompt, sem evidência no CT8) | 18 |
| Não investigado | 2 |
| Não aplicável (exclusivo de 3D) | 8 |
| **Total** | **119** |

| Estado de implementação | Quantidade |
|---|---|
| Planejado | 102 |
| Parcial | 2 |
| Testado | 7 |
| Implementado | 0 |
| Aprovado | 0 |
| Não aplicável | 8 |
| **Total** | **119** |

**Progresso:** 7 recursos testados e 2 parciais, de 111 aplicáveis ao 2D. Atenção: os 7 testados têm documentação "Não confirmado" no CT8. São o WebP (FP-013) e os seis ajustes (FP-146 a FP-151), que vieram do prompt-mestre e não foram localizados no manual. O progresso no CT8 propriamente dito é de dois recursos parciais, e não de sete.

## Bloqueios

- Aprovações do responsável pendentes (acima).
- A decisão de máscaras bloqueia o editor de máscaras, mas não o restante da Etapa 2.

## Próximo passo

1. Quando a decisão de máscaras for tomada, o editor de máscaras.

Sem máscaras, os critérios da Etapa 2 estão cumpridos.

### Preparação do instalador Windows (23/12/2026)
Implementados workflow QA Windows Server 2022/2025, build x64 onedir, instalador por usuário, coleta de avisos, SHA-256 e testes de instalação/desinstalação programados. Revisão de CVE executada localmente: PocketSphinx atualizado no manifesto para 5.1.1, Pillow com aviso residual. Modelo PT local verificado e CLI eSpeak externo com testes de contrato, mantendo extras do código-fonte. Artefato somente de avaliação; licença autoral, obrigações de distribuição, assinatura, validação Windows 10/11 cliente e microfone físico permanecem pendentes. O estado do workflow e seus relatórios devem ser verificados antes de considerar a compilação gerada.
A primeira CI Windows (51245989214) revelou nove falhas comuns de desbloqueio de WAV e um teste ignorado por falta de Flite; corrigidos e 649 testes locais aprovados. A segunda execução deve confirmar o comportamento específico de Windows.
Segunda execução confirmada: 649/649 testes em cada Windows Server 2022 e 2025, instalador de avaliação Windows x64 gerado, instalado e desinstalado com smoke tests aprovados. [Execução/artefatos](https://github.com/SrTristeSad/AnimaFace2D/actions/runs/51246755284). Restam homologação Windows 10/11 cliente, licença autoral/obrigações de distribuição, CVE Pillow e assinatura antes de comercialização.

### Núcleo C++17 (0.1.1)
Deformação regional, geometria de cabeça 2D, proteção da malha e reamostragem RGBA migradas. UI, triangulação, composição virtual e serviços existentes preservados. Benchmark sintético de 1024 px: 11,77 → 48,15 FPS; pico RSS 74,22 → 73,36 MiB. O ganho observado é principalmente CPU, não memória. Consulte TESTING.md. O novo workflow precisa concluir compilação e smoke do instalador; não substitui testes em Windows 10/11 cliente, uso prolongado ou fotos reais.

### Prévia 0.2.0 — migração Lua

Feito: ligação C ABI sem Python, encaixe visual por grupos e pontos, histórico de guias, prévia nativa, componentes virtuais básicos, ZIP .af2d, WAV/microfone, modos/visemas e chaves manuais, exportação PNG. Não retirar a versão anterior nem anunciar distribuição comercial. Pendências: paridade de máscaras/ajustes, fonemas PT offline, edição completa de timeline/clipes/direção, bibliotecas, homologação de recuperação e exportação avançada. Nova CI Linux/Windows 2022/2025 executa LÖVE real e empacotamento portátil. Ver desktop/README.md e TESTING.md.

CI final 51252759128: todos os jobs do workflow Lua aprovados, pacote portátil Windows x64 de avaliação gerado e inspecionado, com teste gráfico e headless também no executável fused. Os runners Windows usaram llvmpipe apenas durante o teste gráfico; pacote não contém Mesa. [Artefatos](https://github.com/SrTristeSad/AnimaFace2D/actions/runs/51252759128). Pendências de paridade acima mantidas.
