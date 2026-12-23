# Distribuição Windows — 0.1.0 (avaliação)

**Não é uma versão comercial homologada.** O projeto permanece sem licença autoral definida pelo responsável. Nenhuma licença do AnimaFace2D foi escolhida ou alterada. O executável não tem assinatura Authenticode. O artefato de CI é somente uma compilação para avaliação, não uma release pública comercial.

## Instalação e uso offline

- Windows x64, Windows 10 2004 (build 19041) ou superior; Windows 11 x64. Alvo de compatibilidade, não certificação. Instalação por usuário, sem administrador, em LocalAppData/Programs/AnimaFace2D.
- O instalador inclui Python, Qt, motor, Vosk, modelo português pequeno e PocketSphinx. Não requer instalação de Python. O modelo não é baixado em runtime.
- Para português, instale separadamente o executável oficial [eSpeak NG](https://github.com/espeak-ng/espeak-ng/releases). Instalação padrão em Program Files/eSpeak NG é detectada; alternativamente configure a variável de ambiente de usuário ANIMAFACE_ESPEAK com o caminho absoluto do espeak-ng.exe. Reinicie o aplicativo. Sem o executável, o caminho de desenvolvimento (phonemizer) continua disponível apenas no código-fonte com os extras de desenvolvimento.
- Para MP4, instale separadamente o [FFmpeg](https://ffmpeg.org/download.html), com libx264 e AAC, no PATH ou configure ANIMAFACE_FFMPEG para o caminho absoluto. Não incluído no instalador; PNG, sequência de PNG e WAV não exigem FFmpeg.
- Não há download de componentes durante a instalação/execução. Os instaladores externos podem ser transferidos e instalados offline. Nenhum recurso é enviado a serviços externos.
- Desinstalação pelo Windows; os projetos do usuário e a pasta de recuperação/logs independente são preservados.

## Build e evidências

O workflow Windows QA executa testes nos runners Windows **Server** 2022 e 2025 (não são Windows 10/11). O job installer depende dos dois. O script compila, testa o executável, instala silenciosamente em pasta temporária, repete o smoke test, desinstala e calcula SHA-256. O job security registra advisories; falhas de segurança não são escondidas. O artefato de avaliação não é liberação comercial. Relatórios JUnit e resultados dos smoke tests ficam nos artefatos da execução.

Em uma máquina Windows com Python 3.12 x64 e Inno Setup 6 instalado:

```powershell
python -m venv build/venv
build/venv/Scripts/python.exe -m pip install -r packaging/requirements-build.txt
python packaging/fetch_model.py build/models
./packaging/build-windows.ps1 -Python build/venv/Scripts/python.exe
```

O download do modelo ocorre somente na preparação da build, com SHA-256 fixado. O script exige o modelo local antes de empacotar. Verifique os logs da execução; não considere a presença do script como prova de build ou teste.

## Homologação nativa pendente (Windows 10 e 11)

Em máquinas/VMs Windows 10 22H2 e 11 x64 limpas, sem Python, executar:
1. Registrar edição, build, arquitetura, hardware, DPI e hash do instalador.
2. Instalar sem administrador e desconectar a rede. Abrir e testar atalhos, importar PNG/JPEG transparentes e fotografias grandes; editar máscara, pontos, olhos, boca e expressões.
3. Instalar eSpeak/FFmpeg externos; gravar pelo microfone físico, importar WAV PT-BR, verificar os três modos, corrigir visemas, editar roteiro e múltiplos clipes.
4. Salvar e reabrir projeto com acentos no caminho; simular encerramento abrupto, recuperar projeto; exportar PNG, sequência, WAV e MP4 com áudio sincronizado.
5. Medir CPU/RAM durante edição e exportação, executar sessão de ao menos duas horas, registrar exceções ou erros e reabrir projeto.
6. Desinstalar e confirmar preservação dos documentos. Verificar reinstalação, DPI 125/150%, áudio real, e Windows Defender/SmartScreen.

Nenhuma dessas etapas manuais será declarada concluída sem evidência.

## Licenças e limites da avaliação

Consulte THIRD_PARTY_NOTICES.md e o inventário de metadados e textos encontrados nos wheels em licenses/. A distribuição usa PyInstaller em pasta (onedir), sem UPX; as DLLs Qt permanecem separadas e substituíveis. Para redistribuição comercial sob LGPLv3, entregar avisos e textos completos LGPL/GPL, fonte correspondente exata dos componentes LGPL e modificações, informar a possibilidade de substituição das DLLs e não restringir engenharia reversa para depuração dessas modificações. Não usar módulos exclusivamente GPL no pacote fechado. Fonte upstream Qt: https://download.qt.io/archive/qt/ ; Qt for Python: https://code.qt.io/cgit/pyside/pyside-setup.git/ ; documentação de licenças: https://doc.qt.io/qtforpython-6/licenses.html . Confirmar fontes e licenças das bibliotecas nativas Qt Multimedia/FFmpeg, OpenBLAS, runtimes e modelo antes de liberar comercialmente. O coletor não pressupõe que o texto de licença esteja no wheel.

A aplicação não impõe uma licença ao usuário neste instalador de avaliação. A decisão de licença autoral, a revisão de obrigações de redistribuição e eventuais patentes de codecs, a homologação nativa e assinatura de código são condições de uma release comercial; não são certificadas por este workflow.

## Evidência da build 23/12/2026
No commit 8a706e7, os dois runners Server passaram 649 testes sem falhas; o build, instalação, smoke tests e desinstalação passaram. [Baixar o artefato de avaliação (ZIP)](https://github.com/SrTristeSad/AnimaFace2D/actions/runs/51246755284/artifacts/17627057974) (requer conta GitHub; expiração configurada em 14 dias). Extraia o EXE e confira SHA256SUMS.txt. A revisão de CVE permanece com o único aviso Pillow e o pacote não é homologado para venda.

### Versão 0.1.1 — motor nativo
O build Windows compila o módulo C++17 com MSVC antes do PyInstaller e verifica explicitamente sua importação. Smoke testa uma pose não neutra no executável empacotado/instalado. Artefato de avaliação esperado: `AnimaFace2D-0.1.1-windows-x64-Setup.exe`; somente considerar gerado após aprovação da execução correspondente. As restrições comerciais e de homologação acima continuam aplicáveis.

### Lua 0.2.0 (portátil de avaliação)
O workflow Lua desktop and C++ native QA compila C ABI com MSVC, verifica SHA-256 do ZIP oficial LÖVE 11.5, executa smoke de fonte/compilado e gera ZIP portátil apenas em caso de sucesso. Executável fused AnimaFace2D.exe com DLLs ao lado, sem runtime Python. O instalador anterior é legado; o novo build não é comercial nem substitui todos os recursos do anterior.
