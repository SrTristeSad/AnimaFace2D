# AnimaFace2D — interface Lua (0.2.0, prévia de migração)

Aplicativo desktop 2D em Lua/LÖVE 11.5 e biblioteca nativa C++17. Não necessita de Python, Qt, servidor, conta ou API para funcionar.

## Executar

Windows: compile com Visual Studio C++ (Developer PowerShell x64) executando `./native/build-windows.ps1` na raiz do repositório. Em seguida, execute `love desktop` (LÖVE 11.5 x64). O workflow **Lua desktop and C++ native QA** publica um ZIP portátil de avaliação quando os testes passam. Extraia todo o ZIP e abra AnimaFace2D.exe, mantendo as DLLs ao lado. Não é instalador comercial.

Linux x64: `sh native/build.sh`; `love desktop`. Use arrastar e soltar para abrir arquivos e o botão Salvar para gravar no diretório de dados do LÖVE.

## Fluxo de encaixe

1. Importe PNG/JPEG/BMP pelo seletor Windows ou arraste a imagem para a janela.
2. Arraste a caixa do rosto inteiro. Os quatro cantos redimensionam; Shift mantém escala uniforme. A alça superior gira em coordenadas de pixels.
3. Clique **Próximo** e selecione olhos/sobrancelhas como grupos, depois nariz/boca. Ajuste fino habilita os 26 pontos; espelhar aplica deltas simétricos às regiões pareadas.
4. Roda do mouse aplica zoom no cursor; botão do meio move a imagem; R restaura o enquadramento. Ctrl+Z e Ctrl+Y desfazem/refazem edições de guias.
5. Clique **Testar rosto**. Escolha expressões ou teste piscada, boca, inclinação e olhar; habilite os olhos/boca virtuais se desejado.
6. Abra ou arraste WAV PCM de 16 bits, até 180 s. Pode gravar via microfone, ouvir, navegar e editar visemas manualmente clicando na faixa Visemas; chaves de expressão/movimento podem ser inseridas no instante atual. A análise fonética automática não foi migrada ainda.
7. Salve um projeto .af2d ou exporte o quadro PNG. Projetos antigos são abertos em espaço original da imagem e a primeira gravação usa uma cópia. Dados não suportados são preservados, com aviso de prévia parcial; exportação é bloqueada nesses casos para não produzir resultado incompleto.

## Estado de migração

A versão Lua é uma prévia verificável do encaixe e animação, não substitui ainda todos os recursos da edição 0.1.1. O código legado permanece no repositório para auditoria/recuperação, mas **não é carregado nem empacotado** na versão Lua. Não declarar paridade antes de portar e testar:

- Recorte/máscara, ajustes de imagem e composição multicamada.
- WEBP (PNG/JPEG/BMP no novo importador), editor completo de olhos/boca e preservação alfa em todos os componentes virtuais.
- Reconhecimento local PT-BR por Vosk/eSpeak, direção facial por roteiro, clipes múltiplos, edição completa da timeline, zoom temporal, interpoladores e biblioteca de movimentos.
- Biblioteca de personagens/recursos e exportação de sequência/MP4/áudio. A recuperação automática básica foi implementada (cópia atômica a cada 60 s durante edição ociosa); homologação em sessões longas ainda pendente.
- Testes de produção Windows 10/11 cliente, microfone físico, qualidade de imagem real e desempenho no hardware alvo.

O ZIP usa o formato anterior (v1–v8 com imagens válidas, metadados/entradas preservados), mas projetos sem camadas não abrem no editor, e dados de rosto/áudio/ajustes fora do recorte migrado não são visualizados integralmente. Limites de RGBA: 8192 px e 40 MP de origem, 16 MP de exportação. O renderer usa o mesmo C++ de 0.1.1 por C ABI; a triangulação Delaunay de 34 vértices é Lua e a prévia RGBA é limitada a 768 px.

### Pacote de avaliação verificado

[CI e artefatos 51252759128](https://github.com/SrTristeSad/AnimaFace2D/actions/runs/51252759128): três ambientes aprovados. O ZIP do Windows x64 tem cerca de 4,55 MiB; contém o aplicativo fused, a DLL C++ e o runtime LÖVE, sem Python/Qt/Mesa. Nos runners Windows, o teste gráfico foi executado com OpenGL por software; em computadores reais é necessário suporte ao OpenGL 2.1 ou OpenGL ES 2 conforme LÖVE. Extraia o ZIP inteiro e execute AnimaFace2D.exe. Não é versão comercial ou paridade integral com a antiga.
