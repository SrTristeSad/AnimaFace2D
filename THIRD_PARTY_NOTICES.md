# Avisos de terceiros

## 23/12/2026 — Exportação MP4 — FFmpeg externo
FFmpeg é um executável opcional instalado separadamente, localizado no PATH ou ANIMAFACE_FFMPEG (H.264 libx264 e AAC). Não foi copiado nem distribuído. As opções de compilação e licenças do binário (incluindo libx264 GPL) devem ser revisadas antes de empacotar comercialmente. PNG e sequência usam Pillow existente; conversão PCM usa NumPy/SciPy existentes. Nenhum novo pacote Python.


## 23/12/2026 — Comportamento e roteiro
Não foram acrescentadas bibliotecas ou modelos de terceiros. O reconhecimento experimental mantém Vosk/phonemizer/eSpeak NG já declarados (licenças a revisar antes de distribuição). O código de envelope, biblioteca e poses é original. Nenhum ativo de CrazyTalk foi incluído.


## 23/12/2026 — Dependências opcionais de desenvolvimento PT-BR
Vosk 0.3.45 (Apache 2.0) e vosk-model-small-pt-0.3 (Apache 2.0 na [página oficial](https://alphacephei.com/vosk/models)); modelo de 31 MB obtido separadamente, não incluído no Git. Phonemizer 3.3.0 (GPLv3+) e eSpeak NG (GPL) via espeakng-loader 0.2.4 foram instalados para experimentar fonemização PT-BR; não distribuídos junto ao repositório. Revisar licenças e dependências transitivas, inclusive a compatibilidade com o modelo de distribuição comercial escolhido, antes de empacotar. Qt Multimedia já integra PySide6. Não há instalador/publicação binária nesta etapa.


## Dependência opcional — PocketSphinx
PocketSphinx 5.0.4 instalado e testado como dependência opcional `[lipsync]`, não redistribuído no código. O wheel contém licença de redistribuição com condições, copyright Carnegie Mellon University (1999–2016); os modelos e demais dependências precisam de inventário e confirmação de licença para o pacote comercial. O FFmpeg/libflite foi usado apenas para gerar fala sintética no ambiente de teste, não foi incluído no repositório. O modelo incluído é EN-US.

## Atualização de 23/12/2026
NumPy 2.3.5 e SciPy 1.17.0 foram usados no ambiente de testes; adicionados como dependências em pyproject.toml (numpy>=1.26, scipy>=1.11). Metadados instalados exibem avisos de direitos autorais e licença BSD com redistribuição condicionada. Não foram copiadas bibliotecas para o repositório. Para distribuição, ainda é necessário inventariar os componentes compilados incluídos nos wheels (BLAS, runtime etc.), respectivos textos de licença e PySide6/Pillow. Nenhum binário Windows está sendo distribuído nesta etapa.

## Estado atual

Nenhum código de terceiros está copiado para este repositório. Dependências de runtime declaradas em `pyproject.toml`: PySide6 e Pillow. Dependência de desenvolvimento: pytest. Todas estão listadas abaixo.

## Candidatos em avaliação (não incluídos)

Ver `TECH_DECISIONS.md`, TD-010.

| Projeto | Situação | Licença |
|---|---|---|
| Rhubarb Lip Sync | Candidato para a Etapa 8 | Não confirmada na leitura desta etapa |
| mesh-avatar-studio | Em investigação | Não verificada |
| wireface | Em investigação | Não verificada |
| MakeItTalk | Descartado para o núcleo | Não verificada |
| formavatar | Não localizado | Não verificada |
| face_animate_2d_3d | Não localizado | Não verificada |

## Bibliotecas planejadas

As licenças abaixo são **esperadas**, a partir do conhecimento geral sobre cada projeto. Devem ser confirmadas no pacote instalado antes da integração.

| Biblioteca | Uso previsto | Licença esperada | Verificar em |
|---|---|---|---|
| PySide6 | Interface (dependência de runtime, já em uso desde a Etapa 1) | Indicada publicamente como LGPL-3.0. O wheel instalado não traz arquivo de licença legível, e a página oficial não foi lida por completo | Confirmar antes da distribuição |
| pytest | Testes (só desenvolvimento, não distribuído) | Não verificada | Não se aplica à distribuição |
| NumPy | Cálculo | BSD-3-Clause | Etapa 4 (ainda não é dependência) |
| SciPy | Triangulação | BSD-3-Clause | Etapa 4 |
| OpenCV | Processamento de imagem | Apache-2.0 | Etapa 2 |
| Pillow | Leitura, transformação e ajuste de imagens (dependência de runtime desde a Etapa 2) | HPND, conforme o texto no `LICENSE` do wheel `pillow-13.0.0`, lido nesta etapa | Confirmar antes da distribuição. O wheel traz bibliotecas nativas com licenças próprias (libjpeg, libpng, libwebp, libtiff, OpenJPEG, libavif, lcms2, FreeType e outras), listadas no `RECORD` do wheel. FreeType tem licença dupla, FTL ou GPLv2, a verificar no pacote |
| FFmpeg | Codificação e mixagem | LGPL ou GPL, conforme a build | Etapa 13 |
| PyInstaller | Empacotamento | GPL com exceção para o bootloader | Etapa 14 |
| Rhubarb Lip Sync | Visemas | A confirmar | Etapa 8 |

## Recursos gráficos

Nenhum recurso gráfico de terceiros está incluído. Os recursos do projeto serão criados do zero ou terão licença verificada e registrada aqui antes da inclusão.

## Recursos proprietários

Não é permitido incluir recursos proprietários do CrazyTalk ou de qualquer outro produto da Reallusion.

## 23/12/2026 — Preparação da distribuição Windows de avaliação

O manifesto fixado está em packaging/requirements-runtime.txt; inventário efetivo e textos encontrados nos wheels são copiados por packaging/collect_notices.py. O build usa PyInstaller onedir (GPL com exceção do bootloader; https://pyinstaller.org/en/stable/license.html) e Inno Setup 6 somente como ferramentas de build. Python: PSF; NumPy/SciPy: BSD-3-Clause, incluindo avisos dos wheels; Pillow 13.0.0: MIT-CMU conforme metadados; PocketSphinx 5.1.1: licença permissiva de redistribuição, verificar texto do wheel compilado; Vosk: Apache-2.0 upstream (https://github.com/alphacephei/vosk-api); modelo vosk-model-small-pt-0.3: Apache-2.0 conforme https://alphacephei.com/vosk/models . Modelo obtido de fonte oficial e conferido por SHA-256. Qt Essentials, Addons e Shiboken: alternativas LGPLv3/GPL e comercial; distribuição planejada sob LGPLv3 onde aplicável, sem Qt WebEngine/PDF. O coletor encontrou ausência de textos autônomos em alguns wheels de Qt e Vosk no ambiente Linux; completar os avisos/fonte correspondente é obrigatório antes de uma release comercial.

Phonemizer GPLv3+ e biblioteca eSpeak GPL não entram no executável de avaliação. O código dispõe de execução de eSpeak NG instalado separadamente por CLI local, sem shell, preservando caminho histórico de desenvolvimento. FFmpeg continua externo (build com H.264/AAC). Não se conclui compatibilidade jurídica pela mera separação de processos: validar modelo de distribuição escolhido pelo autor. Conferir licenças transitivas, componentes C/C++ dos wheels, fontes correspondentes, marcas e patentes. Nenhuma licença do próprio AnimaFace2D escolhida ou alterada.

### Núcleo C++17
Implementação original do projeto, sem nova biblioteca de terceiros em tempo de execução além do runtime padrão do compilador e CPython já utilizado. Setuptools é ferramenta de build, não nova dependência funcional do aplicativo. Mantêm-se os avisos e pendências de distribuição já registrados.

### Interface Lua prévia 0.2.0
O build utiliza o ZIP oficial LÖVE 11.5 x64 (licença zlib/libpng), runtime LuaJIT e dependências incluídas pela distribuição oficial. O script portátil conserva os avisos e DLLs oficiais presentes no ZIP. O motor C++ é original; a embalagem não contém CPython, Qt ou Pillow. Nenhuma autorização de comercialização é inferida desta mudança: revisar inventário do ZIP/runtime e avisos antes de venda.
