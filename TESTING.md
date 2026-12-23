# Testes

## Execução — biblioteca, recursos e recuperação — 23/12/2026
- Baseline e regressão intermediária: 616 aprovados. Execução final: **632 aprovados**, 0 falhas, 0 ignorados, 1 aviso externo anyio, 24,66 s. Linux x86_64, Python 3.12, Qt offscreen; Vosk PT-BR, WAV sintetizado e FFmpeg/ffprobe locais habilitados. 16 testes novos.
- Biblioteca: pacote .afchar independente da imagem original, máscara/recorte/rig/aparência preservados, busca, prévia Qt, inclusão independente, compartilhamento de origem idêntica, renomear/excluir/importar/exportar, limite de caminho e recusa de pacote inválido ou timeline. Render idêntico da camada original e importada.
- Recursos: cópia de camada, substituição da origem compartilhada com dimensões iguais, invalidação de cache, undo/redo, preservação de timeline e WAV, rejeição de dimensão divergente; remoção somente de órfãos reversível. UI exportou bytes de imagem e WAV sem alteração.
- Autosave: timer testado em intervalo reduzido, snapshot independente, arquivo original preservado, não muda dirty/path, ignora estado já gravado, copia projetos sem arquivo, limpa só após salvar/descartar/troca válida, falha de gravação preserva checkpoint anterior, salvamento explícito não permite retorno de snapshot em andamento. Sessões ativas ficam ocultas; cópia corrompida não altera projeto atual.
- Dois subprocessos reais encerrados abruptamente por os._exit: após checkpoint (código 77) e durante troca atômica (78). Recuperação preservou direção facial, áudio e clipes, abriu sem caminho e manteve bytes do arquivo original. No segundo caso, recuperou a última versão concluída e removeu o temporário abandonado. Não foi teste de queda física de energia ou perda do disco.
- Ainda não executados: Windows 10/11, sessões prolongadas e consumo CPU/RAM em projetos grandes, microfone físico, fala natural, instalador. Os testes geraram arquivos temporários fora do repositório.


## Execução — Direção Facial — 23/12/2026
- Baseline: 589 aprovados. Execução final: **616 aprovados**, zero falhas/ignorados, um aviso externo de depreciação anyio, 21,75 s. Linux x86_64, Python 3.12, Qt offscreen; Vosk PT-BR, WAV sintético e FFmpeg/ffprobe locais habilitados. 27 casos novos.
- Validação de tags, intensidade/fade, tempos explícitos, palavras omitidas, alinhamento parcial e estimativa opt-in; rejeição de sintaxe/intervalos inválidos. As 13 atuações mantiveram os três parâmetros labiais em 41 instantes de cada um dos três modos sobre os segmentos AI/MBP do teste; reação de risada em repouso e intensidade verificadas.
- Vosk real: roteiro marcado da amostra PT-BR sintetizada de 4,1445 s produziu três marcações com origem alinhada e ordem correta. Não é validação de fala natural; tempos intrapalavra e qualidade visual continuam aproximados.
- Qt: criação/remoção de marcação, roteiro explícito, pintura e gesto de seleção de intervalo; persistência v8, undo/redo, movimento/divisão/recorte/duplicação/remoção e anexação de voz, conflito rejeitado; imagem RGBA com composição virtual apresentou alteração real no quadro exportado. MP4 com direção facial: 21 quadros a 12 FPS em 64×64, duração de áudio e vídeo com diferença inferior a um quadro, PCM de origem idêntico ao da montagem sem direção. Testes anteriores de PNG/sequência/MP4 e silêncio passaram.
- Windows 10/11, microfone físico, validação de fala natural e variedade de personagens, estabilidade prolongada e desempenho integral não executados nesta etapa. Nenhum WAV, modelo ou arquivo de teste gerado publicado.


## Execução — clipes e exportação PNG/MP4 — 23/12/2026
- Baseline 579 casos. Primeira integração 578 aprovados/1 falha arquitetural: render/exportação importava engine dentro de io/. Corrigido movendo a orquestração para app/exporter.py, sem alterar o teste.
- Execução final **589 aprovados**, 0 falhas, 1 aviso externo anyio, 20,91 s. Linux x86_64, Python 3.12, Qt offscreen, modelos de PT-BR anteriores habilitados; 10 casos novos.
- Montagem de dois clipes PCM com tons distinguíveis de 440/880 Hz e pausa de 0,25 s: posições de amostra, visemas, transformação mover/dividir/recortar/duplicar/remover, sobreposição rejeitada, undo/redo, gravação/leitura v7, validação de banco e clipes de movimento independentes.
- PNG RGBA 64×96 com alfa de fundo, sequência de 14 quadros a 8 FPS, dimensões, numeração, destino existente não sobrescrito e cancelamento; render da malha varia com visemas usando imagem artificial texturizada.
- FFmpeg/ffprobe reais: MP4 64×64, 21 quadros a 12 FPS, duração 1,75 s, codecs H.264/AAC. Diferença entre duração da faixa de vídeo e de áudio abaixo de um quadro. PCM decodificado do MP4: energia nos dois tons esperados e silêncio na lacuna. Duração fracionária 1,72 s a 13 FPS arredondada para 23 quadros, áudio preenchido até a duração de vídeo (diferença menor que 25 ms); cancelamento não modificou MP4 preexistente. Nenhum vídeo ou WAV de teste publicado.
- UI Qt: painel de clipes, WAV montado entregue ao player, diálogo de saída e ajuste de dimensões pares em MP4. Teste de saída física, uso prolongado, 4K, Windows 10/11 e desempenho em hardware modesto pendentes.

## Execução — comportamentos 2D, biblioteca, PT-BR guiado — 23/12/2026
- Baseline 552 testes; integração intermediária 577; execução final: **579 aprovados**, 0 falhas, 1 aviso externo anyio, 19,21 s. Linux x86_64 / Python 3.12 / Qt offscreen. 27 casos novos incluindo modos, RMS/DC, intensidade, piscadas, limiar, duração, oito movimentos, sete expressões, combinação, render, prévia sem áudio, perfil persistente v6 e leitura/gravação v5, undo/redo, fechamento MBP, ditongos, fronteiras acústicas, Escutar sem modelo e UI.
- Mesma amostra sintética eSpeak PT-BR de 4,1445 s: “Olá, bom dia. Meu nome é Alex. Eu gosto de animação e desenho.” Sem roteiro: 2/13 palavras reconhecidas; roteiro guiado: 12/13 (omitiu “olá”), 55 segmentos e 9 formas de visema, incluindo repouso. Não generalizar como taxa de acerto em gravações naturais. Teste opcional real usa ANIMAFACE_TEST_PT_MODEL, ANIMAFACE_TEST_PT_WAV e ANIMAFACE_TEST_PT_TRANSCRIPT.
- Inspeção visual Qt offscreen 1280×800: seis linhas do painel, controles de modo, biblioteca e região automática, waveform, marca temporal. Imagem sintética simples; não homologação artística/fotográfica.
- Perfil RMS isolado de 180 s por repetição da amostra, PCM mono 16 kHz já em memória, 3601 níveis em 0,05 s (uma execução no ambiente Linux, não inclui reconhecimento, decodificação ou renderização). Não é benchmark de FPS, RAM ou Windows.
- Qt/FFmpeg leu WAV real; ambiente sem dispositivo físico de áudio. Não testadas gravação/saída audível, precisão PT-BR de falantes reais, estabilidade prolongada, desempenho em PC modesto ou Windows 10/11.

## Execução — PT-BR, microfone, timeline — 23/12/2026
- Baseline 545 aprovados. Primeira integração: 544 aprovados, 1 falha por expectativa de versão máxima 4 (atualizada para 5, teste de gravação v4 mantido).
- Suite com 7 testes novos: 552 aprovados, 1 aviso externo anyio, 16,20 s (execução final), Qt offscreen Linux; inclui reconhecimento PT-BR real (variáveis ANIMAFACE_TEST_PT_MODEL e ANIMAFACE_TEST_PT_WAV), persistência v5, integridade, undo/redo, interpolação, correção/edição de chaves, forma de onda, WAV PCM e ausência explícita de dispositivo.
- Modelo vosk-model-small-pt-0.3: fala sintética eSpeak NG de 4,14 s (“Olá, bom dia. Meu nome é Alex. Eu gosto de animação e desenho.”): 8 segmentos, reconheceu apenas parte da frase. O teste comprova execução real, não precisão de fala natural. Sem homologação de fonemas ou alinhamento intrapalavra.
- Inspeção visual Qt offscreen 1280×720 com WAV real, waveform e cursor; Qt/FFmpeg identificou PCM 22050 Hz, duração 4,14 s. Detectados 0 dispositivos de entrada e 0 de saída. Portanto não há evidência de gravação física nem reprodução audível; teste de captura sem dispositivo e gravação PCM em arquivo foi executado. Windows 10/11 e teste prolongado permanecem pendentes.
- Não medido nesta etapa: RAM/CPU da timeline, sessões prolongadas, sincronismo em dispositivo físico.

## Composição e lip-sync — 23/12/2026
- Baseline de recuperação 528 testes. Etapa composição + primeiros testes: 537 aprovados; após coarticulação e pálpebra: 544 aprovados. Execução final com análise assíncrona: 545 aprovados, 1 aviso externo de depreciação, 13,11 s.
- Testes novos: estilos inválidos, persistência v4, movimento independente de íris/alfa, boca/dentes, pálpebra, edição Qt, decodificação WAV/estéreo/resample, silêncio, rejeição WAV inválido, continuidade de fronteira, fonemas reais usando PocketSphinx e fala EN-US sintetizada por FFmpeg/libflite. Frase “hello my name is Alex”, duração 1,61 s, 16 segmentos incluindo repouso, CH, L, EH, M, AY, N, EY, Z, AE, K, S.
- Qt offscreen em Linux; inspeção visual do fitting com olhos e boca (desenho sintético). Player Qt ligado ao cursor; saída audível, sincronismo em equipamento real, gravação, português, fotos reais variadas e Windows não homologados.

## Execução de recuperação — 23/12/2026
Ambiente Linux x86_64, Python 3.12.16, PySide6 6.12.1, Pillow 13.0.0, NumPy 2.3.5, SciPy 1.17.0, pytest 9.2.0, Qt offscreen.
- Baseline do ZIP: 501 aprovados em 11,18 s, 1 aviso de depreciação de anyio.
- Após recuperação: 509 aprovados em 11,05 s (8 testes novos).
- Após editor, máscara e malha: 528 aprovados em 11,37 s (19 testes adicionais); os testes do contrato de versão foram atualizados para v3 como versão máxima e v2 para projetos sem dados novos. Sem remoção de testes.
- Reproduzidos antes da edição: FileNotFoundError ao salvar em pasta ausente; timer substituindo imagem de recorte de 3000 por 2048 px.
- Novos casos: limites de armazenamento na importação/salvamento, origem no recorte, timestamp após falha, máscara com alfa preexistente, editor por Qt mouse, persistência e undo/redo, malha com fechamento do domínio, independência regional, pose neutra determinística, alpha de textura opaca, proporções não quadradas, validação de pontos/formato.
- Executada inspeção visual de ambos os diálogos Qt offscreen, com desenho sintético simples. Não é avaliação artística em fotografias reais.
- Benchmark repetível: python tools/bench_face.py --size 512 --frames 120 (e --size 768). 58 triângulos, poses variáveis, imagem sintética. 512²: mediana 21,78 ms, média 43,43 fps, máximo 32,21 ms, CPU 2,85 s, pico RSS 60,2 MiB. 768²: mediana 48,64 ms, média 19,62 fps, máximo 74,52 ms, CPU 6,14 s, pico RSS 67,62 MiB. Inclui apenas processo do motor sem Qt; não comprova 30 FPS no PC-alvo.
- Benchmark imagem da baseline, outras limitações e matriz inicial: AUDIT_2026-12-23.md.
- Não executado: Windows 10/11, microfone, fonemas, timeline, exportação de vídeo/áudio, teste prolongado de vazamento, auditoria de dependências, instalador. Esses recursos ainda não existem ou exigem ambiente Windows.

## Estado atual

Etapa 2 em andamento. A suíte automatizada tem **174 testes**, todos executados e aprovados no ambiente registrado abaixo.

Os testes automatizados atuais cobrem:

| Arquivo | Testes | O que verifica |
|---|---|---|
| `tests/test_project_model.py` | 11 | Modelo do projeto: valores padrão, ida e volta de dados, validação de nome e de carimbos de tempo |
| `tests/test_project_file.py` | 13 | Formato .af2d: gravação, leitura, gravação atômica (falha preserva o arquivo anterior), arquivos corrompidos, versão mais nova |
| `tests/test_architecture.py` | 3 | Regra de dependências de ARCHITECTURE.md, por análise estática dos imports |
| `tests/test_app_controller.py` | 8 | Estado da sessão: alterações não salvas, salvar, salvar como, abrir, falha ao abrir |
| `tests/test_main_window.py` | 11 | Interface (offscreen): título, atalhos, renomear, confirmação de descarte, fechamento bloqueado |
| `tests/test_image_pipeline.py` | 34 | Importação de PNG, JPEG, BMP e WebP, limites, orientação EXIF e ajustes aplicados |
| `tests/test_project_assets.py` | 19 | Formato v2 com imagens dentro do arquivo, leitura de v1 e controlador de importação |
| `tests/test_stage.py` | 15 | Palco: conversão de imagem, zoom, arraste e importação pela janela |
| `tests/test_adjustments_panel.py` | 12 | Painel de ajustes e ligação com o palco e o controlador |
| `tests/test_undo.py` | 10 | Desfazer e refazer: ajustes, união de mudanças seguidas, importação, recorte e salvamento depois de desfazer |
| `tests/test_crop.py` | 14 | Recorte interativo no palco, no painel e na janela; cancelamento e desfazer durante o recorte |
| `tests/test_layers.py` | 7 | Lista de camadas, troca da camada ativa e isolamento de ajustes entre camadas |
| `tests/test_layer_edits.py` | 17 | Renomear e remover camadas, com desfazer, refazer e salvamento consistente |

Não cobertos ainda: testes visuais (Etapa 2 em diante), testes de desempenho, recuperação de falhas com autosave (não implementado), exportação e áudio.

## Plano de testes

Organizado conforme a seção 35 do prompt-mestre. Cada categoria será implementada na etapa indicada.

### Testes automatizados

| Categoria | Etapa prevista |
|---|---|
| Carregamento de imagens | 2 |
| Salvamento e carregamento de projetos | 1 |
| Validação de malhas | 3 e 4 |
| Triangulação | 4 |
| Deformação | 4 |
| Coordenadas UV | 4 |
| Máscaras | 5 |
| Interpolação de parâmetros | 6 |
| Visemas | 8 |
| Keyframes e clipes | 9 |
| Sincronização temporal | 7 e 9 |
| Processamento de áudio | 7 |
| Desfazer e refazer | 1 e 9 |
| Exportação | 13 |
| Recuperação de falhas | 1 |
| Regras de camadas (`core` não importa `ui`) | 1 |

### Testes visuais

Usar imagens de referência cujo uso seja legalmente permitido. Cobrir:

- Fotografias realistas.
- Desenhos cartoon.
- Personagens de anime.
- Olhos grandes e pequenos.
- Boca larga e pequena.
- Rosto assimétrico.
- Imagem com transparência.
- Imagem com fundo.
- Diferentes resoluções.

Os resultados visuais são comparados com imagens de referência aprovadas. Diferenças devem ser descritas, não apenas registradas como "passou".

### Situações problemáticas

- Imagem inválida.
- Áudio inválido.
- Projeto corrompido.
- Arquivo ausente.
- Falta de espaço em disco.
- Cancelamento de exportação.
- Fechamento inesperado.
- Alterações não salvas.
- Projeto extenso.
- Malha degenerada.

## Desempenho

Os testes de desempenho serão reproduzíveis e registrarão:

- FPS de reprodução.
- Consumo de RAM.
- Tempo de carregamento.
- Tempo de análise de áudio.
- Tempo de exportação.
- Quantidade de vértices.
- Duração do projeto.
- Hardware utilizado (CPU, RAM, GPU, sistema operacional).

Metas iniciais, a confirmar por medição na Etapa 4:

- Reprodução responsiva no palco em 720p.
- Deformação de malha com quadro calculado sem travar a interface.

Nenhum valor de desempenho será declarado sem medição registrada aqui.

### Medição: custo de renderização e limite de pixels (2026-12-19)

- **Hardware:** Intel Xeon (processador virtual), 2 CPUs, 8023 MB de RAM, Linux x86_64.
- **Software:** Python 3.13.18, Pillow 13.0.0.
- **Método:** `tools/bench_render.py`, um processo novo por cenário. Gradiente em vez de ruído, porque ruído ultrapassa o limite de 64 MB do arquivo. Mediana de 5 renderizações da camada, com rotação, escala, brilho, contraste e opacidade aplicados. Memória de pico pelo `ru_maxrss` do processo.
- **Linha de base:** commit `e4314ea`, sem o limite de pixels, extraído com `git archive`.

| Cenário | Versão | Saída | Resultado | Mediana | Memória de pico |
|---|---|---|---|---|---|
| 6000×4000, rotação 15°, escala 150% | e4314ea | 83,3 MP | renderizado | 5,00 s | 1853 MB |
| 6000×4000, rotação 15°, escala 150% | atual | 83,3 MP | recusado em 36 µs, sem renderizar | — | — |
| 6000×4000, rotação 15°, escala 100% | e4314ea | 37,0 MP | renderizado | 2,42 s | 900 MB |
| 6000×4000, rotação 15°, escala 100% | atual | 37,0 MP | renderizado | 2,42 s | 900 MB |

Leitura: o limite evita o cenário mais caro, mas não o torna mais rápido. Para um caso dentro do limite, o custo é o mesmo, então o planejamento não adiciona custo mensurável. Não foi medido nenhum caso de prévia, porque a prévia ainda não existe.

Não medido: Windows, outros processadores, GPU e imagens de outros formatos.

### Medição: prévia e cache (2026-12-19)

- **Hardware, software e método:** os mesmos da medição anterior. `tools/bench_render.py`, um processo por cenário, 5 repetições por medição. A renderização completa limpa o cache antes de cada chamada, para ser comparável com a linha de base, que decodificava a cada chamada.
- **Prévia fria:** primeira chamada, com decodificação. **Prévia quente:** mediana com o cache preenchido, que é o caso do palco enquanto um controle é arrastado.

| Cenário | Saída completa | Renderização completa (mediana) | Prévia fria | Prévia quente (mediana) | Memória de pico |
|---|---|---|---|---|---|
| 6000×4000, rotação 15°, escala 100% | 37,0 MP | 2,37 s | 0,68 s | 0,52 s | 900 MB |
| 6000×4000, rotação 0°, escala 100% | 24,0 MP | 0,53 s | 0,41 s | 0,23 s | 622 MB |

Leitura: a prévia quente é cerca de 4,6 vezes mais rápida no primeiro cenário e cerca de 2,3 vezes no segundo. Medição de etapas, na mesma máquina: redução de 24 MP para 2048 pixels, 0,34 s com LANCZOS direto e 0,08 s com redução por fator inteiro antes dele.

Não medido: prévia após uma sequência longa de mudanças, consumo de memória do cache ao longo do uso, Windows.

### Arraste de controle (2026-12-20)

- **Hardware e software:** os mesmos da medição anterior (Intel Xeon, 2 CPUs, 8 GB, Linux; Python 3.13.18; PySide6 6.12.1; janela offscreen).
- **Método:** `tools/bench_drag.py`. Imagem de 6000×4000, 60 eventos do controle de brilho, um evento a cada 16 ms, seguidos de soltar o controle. Conta renderizações de prévia e o tempo gasto nelas. O mesmo script foi rodado no commit `b68becc` (antes) e na árvore de trabalho (depois), na mesma sessão.

| Versão | Renderizações de prévia | Tempo de renderização | Duração do arraste |
|---|---|---|---|
| b68becc (uma renderização por evento) | 60 | 14,6 s | 15,9 s |
| Atual (agendada a cada 40 ms) | 20 | 4,7 s | 5,7 s |

Leitura: o agendamento corta o trabalho em cerca de três vezes e deixa o valor final correto. A interface ainda fica ocupada durante as renderizações, porque elas são síncronas. Este número não é fluidez: é a quantidade de trabalho, medida na mesma máquina.

Não medido: Windows, outros processadores, tamanhos de imagem diferentes de 6000×4000 e gestos reais com mouse.

### Arraste com rascunho (2026-12-20)

Mesmo script e máquina, 60 eventos a cada 16 ms, imagem de 6000×4000. A linha de base é o commit `8ef2994`, extraído com `git archive` e rodado com o mesmo `tools/bench_drag.py`.

| Versão | Renderizações | Tempo de renderização | Duração do arraste |
|---|---|---|---|
| 8ef2994 (prévia de 2048 px a cada 40 ms) | 20 | 4,69 s | 5,68 s |
| Atual (rascunho de 1024 px, prévia final ao acomodar ou soltar) | 21 | 2,42 s | 3,11 s |

Leitura: o rascunho corta o tempo de renderização durante o arraste pela metade. A interface ainda fica ocupada durante cada rascunho. Este número mede trabalho, não fluidez.

## Como registrar um resultado

Para cada execução, registrar:

- Data e commit testado.
- Comando executado.
- Hardware e sistema operacional.
- Resultado (aprovado, reprovado, não executado).
- Motivo, se não executado.

## Registro de execuções

| Data | Commit | Escopo | Resultado | Observação |
|---|---|---|---|---|
| 2026-12-19 | — | Etapa 0 (documentação) | Não aplicável | Sem código; nenhum teste executado |
| 2026-12-19 | Primeiro commit da Etapa 1 | Etapa 1: 46 testes | 46 aprovados, 0 reprovados | Ambiente: Linux, Python 3.13.18, PySide6 6.12.1, pytest 9.2.0, Qt em modo offscreen. Não executado em Windows |
| 2026-12-19 | Etapa 2 em andamento (importação, ajustes, palco, painéis, desfazer, recorte e lista de camadas) | Etapa 2: 157 testes no total | 157 aprovados, 0 reprovados | Ambiente: Linux, Python 3.13.18, PySide6 6.12.1, Pillow 13.0.0, pytest 9.2.0, Qt em modo offscreen. Não executado em Windows |

Verificação estática: `pyflakes src tests` sem avisos.

Verificação manual: a janela principal foi renderizada offscreen e inspecionada em imagem. O programa também foi iniciado pelo ponto de entrada `python -m animaface2d` sem erros.

Não executado: Windows 10 e 11, telas de alta densidade de pixels, distribuição empacotada.
| 2026-12-19 | Etapa 2: lista de camadas | Etapa 2: 157 testes no total | 157 aprovados, 0 reprovados | Mesmo ambiente. Não executado em Windows |
| 2026-12-19 | Etapa 2: renomear e remover camadas | Etapa 2: 174 testes no total | 174 aprovados, 0 reprovados | Mesmo ambiente. Não executado em Windows |
| 2026-12-19 | a08bdb6 (agrupamento de comandos e restauração de recursos) | Etapa 2: 202 testes no total | 202 aprovados, 0 reprovados | Mesmo ambiente. Não executado em Windows |
| 2026-12-19 | Este commit (robustez do `.af2d`, testes de regressão do histórico e de compatibilidade) | Etapa 2: 231 testes no total, incluindo 29 de `tests/test_robustness.py` | 231 aprovados, 0 reprovados | Mesmo ambiente. Não executado em Windows |
| 2026-12-19 | Limite de pixels da imagem final (TD-013) | Etapa 2: 461 testes no total, incluindo 230 de `tests/test_output_limits.py` | 461 aprovados, 0 reprovados | Mesmo ambiente. Não executado em Windows. Um defeito encontrado pelo teste (verificação na abertura pulava camadas sem recorte) foi corrigido antes do commit |
| 2026-12-19 | Prévia reduzida e cache de imagens decodificadas (TD-014) | Etapa 2: 479 testes no total, incluindo 18 de `tests/test_preview.py` | 479 aprovados, 0 reprovados | Mesmo ambiente. Não executado em Windows. Defeito encontrado pelo teste e corrigido: `DecodeCache` vazio é falso em Python, e o construtor descartava o cache recebido (`or` no lugar de comparação com `None`) |
| 2026-12-19 | Registro de erros em arquivo (TD-015) | Etapa 2: 489 testes no total, incluindo 10 de `tests/test_error_log.py` | 489 aprovados, 0 reprovados | Mesmo ambiente. Não executado em Windows. O fixture `conftest.py` isola o registro em pasta temporária: nenhum teste grava na pasta do usuário. Verificado por mutação: sem o registro em `_report`, um teste falha |
| 2026-12-20 | Atualização do palco durante o arraste (TD-016) e mapeamento de exceções do Pillow | Etapa 2: 496 testes no total, incluindo 7 de `tests/test_drag_preview.py` e ajuste de 1 teste existente | 496 aprovados, 0 reprovados | Mesmo ambiente. Não executado em Windows. Verificado por mutação: renderizar a cada evento faz 3 testes falharem. O teste existente de pixels do palco passou a esperar o intervalo, porque o contrato de atualização imediata mudou de propósito |
| 2026-12-20 | Rascunho de 1024 px durante o arraste e prévia final ao acomodar ou soltar (TD-016) | Etapa 2: 501 testes no total, incluindo 12 de `tests/test_drag_preview.py` | 501 aprovados, 0 reprovados | Mesmo ambiente. Não executado em Windows. Verificado por mutação: sem o intervalo de acomodação, 2 testes falham |

Verificação de robustez por mutação: a checagem de entrada criptografada foi removida de propósito e `test_encrypted_flag_is_rejected_before_reading` falhou; o arquivo foi restaurado e conferido byte a byte. Um primeiro teste de limite de entradas não excedia o limite real e foi corrigido.


## Revisão de interface, desempenho e segurança (2026-12-23)

- Suite integral: `QT_QPA_PLATFORM=offscreen ANIMAFACE_TEST_PT_MODEL=/tmp/af-model/vosk-model-small-pt-0.3 ANIMAFACE_TEST_PT_WAV=/tmp/af-pt.wav ANIMAFACE_TEST_PT_TRANSCRIPT='Olá, bom dia. Meu nome é Alex. Eu gosto de animação e desenho.' pytest -q`. **643 aprovados, nenhum reprovado ou ignorado**, 23,42 s. Um aviso de compatibilidade futura do plugin anyio com pytest. O modelo e WAV de teste são recursos locais da sessão, não novos recursos distribuídos.
- Ambiente: Linux x86_64, AMD EPYC 9V74 (9 CPUs visíveis), Python 3.12.16, PySide6 6.12.1, Pillow 13.0.0, NumPy 2.3.5, SciPy 1.17.0, FFmpeg 7.1.6, Qt offscreen. `pip check` sem conflitos de dependências.
- Interface: inspeção visual em 1280×800 e 960×600; teste de geometria dos controles da timeline, edição real da tabela de visemas e rolagem do inspetor. Não equivale à validação em Windows.
- Segurança: novos testes de limites de ZIP, imagens, recursos, argumentos FFmpeg, cache e interface em `tests/test_polish_security.py`. Escopo e riscos residuais em `SECURITY_REVIEW_2026-12-23.md`.

### Medições comparativas

Mesma máquina, linha de base local 02b20b6 (árvore idêntica à main d084adf) e versão revisada; uma execução de cada cenário, sem garantia estatística.

| Cenário | Antes | Depois |
|---|---:|---:|
| Arraste 24 MP: 60 eventos, 21 renderizações, tempo de renderização (`tools/bench_drag.py`) | 4,276 s | 0,316 s |
| Arraste: duração total | 5,621 s | 1,659 s |
| Editor 4.000 visemas: pico RSS (`tools/bench_visemes.py`) | 342,32 MiB | 182,54 MiB |
| Editor 4.000 visemas: construção do editor | 1,533 s | 0,003 s |
| Motor isolado 512×512, 120 quadros (`tools/bench_face.py`): FPS / CPU / pico RSS | 43,68 / 2,749 s / 60,16 MiB | 40,72 / 2,942 s / 59,21 MiB |
| Motor isolado 1024×1024, 120 quadros: FPS / CPU / pico RSS | 11,64 / 10,329 s / 78,17 MiB | 11,63 / 10,305 s / 74,17 MiB |

O ganho principal é a redução de trabalho repetido e widgets; não há ganho demonstrado de FPS do motor isolado (512×512 apresentou resultado inferior nesta amostra). O RSS é do processo, não somente do componente.

Teste de repetição do motor com composição de olhos e boca em 512×512: 600 quadros em 15,55 s, executado simultaneamente à suíte. RSS em MiB a cada 100 quadros: 58,67; 58,76; 58,81; 58,85; 58,89; 58,94. Crescimento de 0,27 MiB entre a primeira e a última amostra; não comprova ausência de vazamentos em sessões de horas.

Pendências: Windows 10/11 nativo, dispositivos reais de gravação/reprodução, testes prolongados do processo completo, equipamentos modestos, scanner de vulnerabilidades de dependências, instalador e validação de distribuição.

## Preparação de distribuição (23/12/2026)
- Linux x86_64, Python 3.12, Qt offscreen, modelo local real Vosk e áudio sintético PT-BR: 646 testes aprovados (22,84 s), um aviso externo do pytest/anyio, ainda com PocketSphinx 5.0.4 instalado nessa execução. Três novos testes de contrato de integração eSpeak e descoberta do modelo. A mudança de pin para 5.1.1 requer nova execução; compilação do sdist em andamento nesta etapa.
- Fixture reproduzida por packaging/generate_pt_audio.py: mesmo SHA-256 do WAV anterior; extração de modelo com hash verificada.
- Bandit 1.9.4, quatro achados baixos relacionados a subprocessos, zero médios/altos. pip-audit do manifesto corrigido: um aviso não resolvido (Pillow); ver relatório de segurança.
- Windows Server CI e instalador ainda precisam de resultado da execução; Windows 10/11 cliente e dispositivos de áudio físicos não executados neste ambiente Linux.
- Atualização concluída no Linux: compilado PocketSphinx 5.1.1 a partir do sdist com GCC/G++, instalado e retestado. **647 aprovados, zero reprovados/ignorados, 23,68 s**, um aviso externo anyio/pytest. Quatro testes novos (inclui rejeição de caminho relativo FFmpeg). `pip check` passou.
- PyInstaller 6.22.3 onedir no Linux: compilação concluída e executável iniciado em Qt offscreen. Relatório JSON: `{"image_project_png":"ok","qt_window":"ok","pocketsphinx":"ok","vosk_model":"ok"}`. O teste abriu janela, importou imagem, salvou/reabriu projeto, exportou PNG e carregou ambos modelos. Ambiente Linux amplo, não usado para inferir tamanho do instalador Windows. Avisos de áudio por falta de dispositivo/serviço no ambiente; não há teste de microfone físico. Coleta de licenças executada e inventário JSON gerado. Script PowerShell/Inno ainda não executados localmente.

### Primeira execução Windows Server e correção de bloqueios
[Actions 51245989214](https://github.com/SrTristeSad/AnimaFace2D/actions/runs/51245989214), commit a9034cf: Server 2022 637 aprovados, 9 falhas, 1 ignorado (27,73 s); Server 2025 637 aprovados, 9 falhas, 1 ignorado (31,98 s). As nove falhas em ambos foram WinError 32: sete por WAV da timeline ainda aberto no backend Qt; duas por cancelamento com shim FFmpeg do Chocolatey cujo processo filho reteve audio.wav. Installer não executado nesta tentativa. Bandit aprovado (médio/alto); pip-audit reportou Pillow residual. Corrigido descarte síncrono do QMediaPlayer antes de substituir/apagar áudio, inclusive no diálogo labial, e encerramento do encoder por EOF com espera e término da árvore iniciada se necessário. A amostra inglesa testada por eSpeak local substitui a dependência de Flite ausente no FFmpeg Windows. Novos testes verificam descarte do reprodutor e EOF antes de esperar o encoder. Nova suíte Linux, com modelo PT real, áudio PT e EN sintéticos e PocketSphinx 5.1.1: **649 aprovados, 0 falhas, 0 ignorados**, 25,52 s. Segunda execução Windows necessária para validar as correções no sistema afetado.

### Segunda execução Windows Server e instalador aprovado
[Actions 51246755284](https://github.com/SrTristeSad/AnimaFace2D/actions/runs/51246755284), commit de código 8a706e7: Windows Server 2022 Datacenter build 20348, **649 aprovados em 32,07 s**; Windows Server 2025 Datacenter build 26100, **649 aprovados em 22,97 s**. Zero falhas e zero ignorados em ambos. PocketSphinx 5.1.1 compilado para Windows x64. Job installer compilou PyInstaller, executou smoke test, compilou Inno Setup, instalou silenciosamente em pasta temporária, repetiu smoke e desinstalou com sucesso. Artefato de avaliação [17627057974](https://github.com/SrTristeSad/AnimaFace2D/actions/runs/51246755284/artifacts/17627057974), 165.416.171 bytes compactados, SHA-256 do ZIP informado pelo GitHub: 636fb4b66a757c8229016bccb14b05567ace773305e797d6d2a2367ca1c4abb3. Nome do instalador: AnimaFace2D-0.1.0-windows-x64-Setup.exe. A verificação do hash do EXE pode ser feita com SHA256SUMS.txt dentro do artefato. Job security intencionalmente falhou por CVE-2026-137940 (Pillow); não é uma aprovação comercial. A varredura local adicional com extras PT de desenvolvimento também retornou somente o aviso Pillow. Não foram testados Windows 10/11 cliente, microfone físico, assinatura ou sessão prolongada em Windows.

## Motor C++ — 0.1.1

Linux x86_64, CPython 3.12.16/GCC 14.2, host AMD EPYC; imagens sintéticas RGBA, 58 triângulos, sem Qt. Benchmark local de uma execução por configuração, não FPS do aplicativo completo nem teste em hardware modesto.

| Configuração | FPS Python / C++ | Tempo CPU Python / C++ | Pico RSS MiB Python / C++ |
| --- | ---: | ---: | ---: |
| 256², 120 quadros | 124,99 / 845,91 | 1,196 / 0,250 s | 55,01 / 54,67 |
| 512², 120 quadros | 43,53 / 216,56 | 2,758 / 0,561 s | 59,20 / 58,30 |
| 1024², 120 quadros | 11,77 / 48,15 | 10,191 / 2,492 s | 74,22 / 73,36 |
| 2048², 24 quadros | 2,94 / 10,10 | 8,139 / 2,370 s | 150,43 / 149,37 |
| 1024², 40 quadros, alfa e composição | 10,93 / 40,30 | 3,711 / 0,993 s | 75,83 / 75,27 |

Reproduzir: `python setup.py build_ext --inplace`; `python tools/bench_face.py --backend native --size 1024 --frames 120` e repetir com `--backend python`. Composição: `--transparent --composition`.

22 novos casos de teste, incluindo 600 combinações de pose/rig/proporção, equivalência geométrica (tolerância 2e-14), preservação de imagens neutras, alfa, composição, determinismo concorrente e validação de entradas. Erro médio de cor pré-multiplicada em amostras sintéticas: gradiente ~0,19/255, cartoon ~0,03/255, ruído ~0,8/255. A cobertura de bordas e arredondamento diferem da referência; pixels isolados de alto contraste podem diferir significativamente. Não houve homologação visual com fotos naturais.

Stress C++ separado com AddressSanitizer e UndefinedBehaviorSanitizer (Linux): 1.000 renders e 1.000 entradas inválidas, sem diagnósticos; detecção de vazamentos desativada para evitar ruído do runtime CPython. Não comprova ausência de vazamentos. Reproduzir:
```sh
mkdir -p /tmp/af-native-sanitizer
PYTHONPATH=src python -c 'from animaface2d.engine.warp import FaceMesh; from animaface2d.core.face import FaceRig; from pathlib import Path; m=FaceMesh(FaceRig(),backend="python"); d=Path("/tmp/af-native-sanitizer"); (d/"vertices.bin").write_bytes(m._native_vertices); (d/"triangles.bin").write_bytes(m._native_triangles)'
g++ -O1 -std=c++17 -fPIC -shared -fsanitize=address,undefined -fno-omit-frame-pointer $(python3-config --includes) src/animaface2d/engine/native/face.cpp -o /tmp/af-native-sanitizer/_face_native.so
LD_PRELOAD="$(g++ -print-file-name=libasan.so)" ASAN_OPTIONS=detect_leaks=0:halt_on_error=1 UBSAN_OPTIONS=halt_on_error=1 python tools/stress_native.py /tmp/af-native-sanitizer
```

Suite de regressão exige o módulo compilado na CI via `ANIMAFACE_REQUIRE_NATIVE=1`. Validação Windows cliente e microfone físico continuam pendentes.

Execução final local: **671 aprovados, nenhum reprovado ou ignorado**, 24,08 s; um aviso externo de compatibilidade futura do anyio. Incluiu os modelos e amostras de fala PT/EN existentes. O teste de atualização do brilho passou a aguardar a condição com prazo limitado, em vez de depender de uma espera fixa do Qt.

Revisão adicional do rasterizador: limitar o parâmetro de interseção da aresta evita extrapolações no caso de linhas quase horizontais admitidas pela tolerância. Regressão inteira repetida: 671 aprovados (23,62 s), teste de caso-limite nativo aprovado e stress ASan/UBSan repetido sem diagnósticos.

## Prévia Lua 0.2.0
Local Linux: `texlua desktop/tests/rig_test.lua` (7 testes e 300 rigs perturbados); `texlua desktop/tests/core_test.lua` (5 testes JSON/ZIP/WAV/poses/limite de imagem); todos os arquivos Lua analisados por texluac. `sh native/build.sh` cria a biblioteca C ABI standalone. Harness C++ com ASan/UBSan, 1.000 renders determinísticos, entradas inválidas, CRC32, gravação/leitura atômica: aprovado com ASAN_OPTIONS=detect_leaks=0 (LeakSanitizer não é suportado sob ptrace no host). Não equivale a ausência de vazamentos. O host não possui LÖVE/LuaJIT; a CI executará os mesmos testes lógicos em LuaJIT e um smoke gráfico real: importar imagem sintética, arrastar guias, undo/redo, raster, exportar PNG, salvar/abrir projeto com WAV/visema e renderizar screenshots. Windows também testa executável fused. Não há homologação manual do novo editor, microfone físico ou fala natural.

Regressão do adaptador legado após separação da ABI: 671 testes aprovados em 24,00 s, um aviso externo anyio. Nenhum código legado removido.

Primeira CI Lua (51251451502): Linux aprovou LuaJIT, C++ com ASan/UBSan (inclusive LeakSanitizer padrão do runner) e smoke LÖVE real, com capturas de encaixe/animação. Windows 2022/2025 detectaram falta de include explícito <string> para std::to_string em files.cpp; corrigido. Inspeção das capturas identificou texto Salvar como quebrado e botões inferiores parcialmente cortados; layout ajustado, guias curvas e fixture de desenho original melhorados. Acrescentado teste de recuperação atômica real no smoke. Resultado da próxima CI deve confirmar as correções.

Segunda CI 51251740311: MSVC compilou arquivos, mas o linker exigiu user32.lib para GetActiveWindow; vinculação corrigida. Linux passou lógica e C ABI; smoke falhou especificamente por diretório de recuperação ainda não criado em uma instalação limpa. Criação explícita do diretório, correção também para exportação Linux e tratamento de cancelamento do diálogo Windows. Nova execução necessária.

Terceira CI 51251906055: Linux aprovou integralmente (inclusive novo teste de recuperação); os dois MSVC compilaram a DLL e passaram ao smoke gráfico, que não encerrou no prazo observado. Quarta CI acrescenta timeout de 90 s, captura stdout/stderr, driver de áudio nulo somente durante QA e caminho absoluto para fonte, além de handler de bootstrap de testes.

QA adicional: teste LÖVE headless separado valida FFI, raster RGBA, PNG e projeto com WAV no Windows sem contexto OpenGL. O pacote só é carregado como avaliação se os dois testes headless (fonte e fused) aprovarem; smoke gráfico continua obrigatório para a aprovação completa da CI.

A quarta CI Windows 2022 registrou explicitamente "Unable to create OpenGL window": o driver do runner virtual não atende OpenGL 2.1. A CI usa Mesa llvmpipe apenas para testes gráficos, com SHA-256 verificado, depois da criação do ZIP portátil; o pacote do usuário não inclui Mesa. Testes Windows cliente com GPU real ainda pendentes.

**CI Lua final aprovada — [51252759128](https://github.com/SrTristeSad/AnimaFace2D/actions/runs/51252759128), commit 40c16bb.** Linux: 12 testes LuaJIT, 300 rigs, stress C++ com ASan/UBSan e smoke gráfico + headless aprovados. Windows Server 2022 e 2025: MSVC x64, smoke fonte/fused headless e gráfico aprovados; contexto OpenGL 4.6 Mesa llvmpipe apenas no runner. ZIP Windows Server 2022 inspecionado: 15 entradas, 4,55 MiB compactado / 10,80 MiB extraído, CRC de todas entradas aprovado, sem CPython/Qt/Mesa. SHA-256 do ZIP interno: 2caae6ab8dc54766f53ef0c1b96e07f5c2430a207f5e7556c35e960b39b7427c. Capturas de tela reais foram inspecionadas e os problemas de corte/texto corrigidos. Não implica homologação em hardware físico, microfone, PT automático ou demais pendências da migração.
