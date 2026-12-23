# Referência: CrazyTalk 8 (recorte 2D)

## Revisão do recorte Standard — 23/12/2026
A matriz oficial de edições (https://www.reallusion.com/go/crazytalk/Crazytalk8-SE-Upgrade/download.html) confirma que Standard tem ator 2D, lip-sync, Talk/Listen, auto motion básico, clipes, puppet, edição básica de timeline e exportação. Controle granular de chaves, várias trilhas de áudio e perfis/auto motion avançados pertencem ao PRO/Pipeline. Recursos pedidos explicitamente por Alex são requisitos próprios mesmo quando excedem Standard. A leitura direta de Face Fitting, Background Mask, VividEye, Mouth Settings, Adding Voice e Auto Motion Settings está registrada com URLs em AUDIT_2026-12-23.md. A interface criada é própria, sem código/recursos gráficos da referência.

Este documento registra o que foi **verificado** na documentação pública da Reallusion durante a Etapa 0, o que ficou **pendente** e as **divergências** entre o prompt-mestre e a documentação real.

Data da pesquisa: 2026-12-19.

## 1. Método e limites

- Fontes lidas por busca e leitura de páginas oficiais (manual.reallusion.com, reallusion.com) e, como complemento, do manual do CrazyTalk 7 para funções 2D que não apareceram nas páginas do CT8.
- Não foi possível navegar o índice completo do manual CT8 (`Default.htm`): a página inicial não expõe o sumário em texto. Por isso, o catálogo abaixo é **parcial**.
- Não foram assistidos vídeos demonstrativos, tutoriais de terceiros nem capturas de tela da interface. Nenhuma dessas fontes foi usada como evidência.
- Todas as funcionalidades listadas no `FEATURE_PARITY.md` com status "Confirmado" têm origem em página lida nesta pesquisa. Itens com "Confirmado (CT7)" vêm do manual da versão anterior e precisam de confirmação no CT8.

## 2. Fontes consultadas

| Fonte | Conteúdo útil | Como foi obtida |
|---|---|---|
| Manual CT8 — "Creating 2D Actor" (`manual.reallusion.com/CrazyTalk_8/ENU/Content/Resources/CT8/04_Talking_Image/Creating_2D_Actor.htm`) | Fluxo de criação de ator 2D | Busca + leitura |
| Manual CT8 — "Full Face Control Puppeteering" (`.../08_Animation/Facial_Puppeteering/Full_Face_Control_Puppeteering.htm`) | Face Puppet: ativação, gravação, atalhos | Busca + leitura |
| Manual CT8 — "Adding or Modifying Lip-sync Keys" (`.../09_Timeline/Animation_Tracks_for_Character_Head.htm`) | Trilha Lips, Lips Editor, visemas citados | Busca + leitura |
| Página oficial do Auto Motion (`reallusion.com/crazytalk/auto-motion.html`) | Categorias e parâmetros do Auto Motion | Busca + leitura |
| Página oficial de saída (`reallusion.com/crazytalk/output.html`) | Formatos de exportação | Busca + leitura |
| Manual CT8 — Welcome (`.../01_Welcome/Welcome.htm`) | Versão de lançamento e introdução do 3D Head | Leitura |
| Manual CT7 — "VividEye Technology", "Eyeball Transform", "Eyeball Iris Color", "Specifying Face Orientation and Style" | Olhos virtuais, orientação facial, ajuste automático (CT7) | Busca + leitura (apenas resultados de busca) |
| Manual CT5/CT6 — "Converting Text to Speech", "Lip synchronizing" | Texto para fala e sincronização labial em versões antigas | Apenas títulos e URLs de busca |
| Manual CT8 — "Content Manager and Scene Manager" (`.../01_User_Interface_Introduction/Content_Manager_and_Scene_Manager.htm`) | Abas de categoria, bibliotecas, miniaturas, atalho F4 | Busca + leitura |
| Manual CT8 — "Adding Voice to a Character" (`.../08_Animation/Adding_Voice_to_a_Character.htm`) | Quatro formas de adicionar voz | Busca + leitura |
| Manual CT8 — "Editing the Background Mask" e "Auto Mode" (`.../04_Talking_Image/Creating_a_Face_From_a_Photo/`) | Máscara de fundo, Auto Mode, Manual Mode | Busca + leitura |
| Manual CT7 — "Mouth Settings", "Teeth Settings", "Lips Settings" | Dentes, lábios e templates de dentes | Busca + leitura |
| Manual CT7 — "Eyeball Transform" e "Full Face Control Puppeteering" | Ajuste do globo ocular; modos do Face Puppet | Busca + leitura |
| Manual CT8 — "Auto Motion Settings" (`.../08_Animation/Auto_Motion/Auto_Motion_Settings.htm`) | Painel do Auto Motion: abas Global e Parts, controles | Busca + leitura |
| Manual CT8 — "Parts Movements for Auto Motion Settings Panel" (`.../08_Animation/Auto_Motion/Parts_Movements_for_Auto_Motion_Settings_Panel.htm`) | Partes faciais e superiores controladas pelo Auto Motion | Busca + leitura |
| Manual CT8 — "Introducing the Timeline" (`.../09_Timeline/Introducing_the_Timeline.htm`) | Trilhas, reprodução, zoom, chaves, Loop, Repeat, Speed, intervalos | Busca + leitura |
| Manual CT8 — "Calibrating Eyeballs, Teeth and Tongue" (`.../04_Talking_Image/Creating_a_3D_Head/...`) | Calibração de olhos, dentes e língua na cabeça 3D (fora do escopo 2D) | Busca + leitura |
| Manual CT7 — "Adding a Background Image" (`.../03_Actor/Background_Image.htm`) | Fundo por imagem e cor sólida | Busca + leitura |
| Manual CT7 — "Introducing the Timeline" | Versão anterior, mantida para comparação | Busca + leitura |

## 3. Achados 2D confirmados no CT8

### 3.1 Criação de ator 2D
- O ator 2D é criado por **Create New Actor** na barra de ferramentas, seguido do botão **2D** no painel **Create New Actor**.
- Formatos de entrada citados: **jpg, jpe, jpeg, png, bmp, tga, gif**. WebP **não** aparece na lista.
- Recomenda-se imagem **frontal e plana**, sem inclinação de cabeça. Fotos com perspectiva forte não são recomendadas.
- Um **Creating Actor Wizard** conduz as etapas: *Image Processing*, *Auto Fit Anchor Points*, *Face Fitting* e *Specifying Face Orientation and Style*.
- Olhos e dentes virtuais: **VividEye Technology for 2D Actors** e **Mouth Settings**.
- Plano de fundo: **Editing the Background Mask** e **Configuring the Background Settings**.

### 3.2 Auto Motion
- Gera movimento a partir de áudio. Categorias na página oficial: **Talk, Sing, Listen, Fun, Dance, Functional**.
- Parâmetros citados: suavidade (*smoothness*), efeito de mola (*spring*) com opção *Advanced Springs*, limite de volume, *Time Offset*, *Motion Curve*, *Ping-Pong*, *Blend Motion*.
- A página afirma que há **Auto Motions clássicos 2D** (cabeça, olhos, expressões) além dos 3D.
- Há uma regra de compatibilidade com lip sync: **Lip-sync constraint over the Auto Motion** preserva formas de boca escolhidas manualmente.
- Botão **Apply** no painel *Auto Motion Settings* aplica a restrição a todas as chaves labiais do clipe.

### 3.3 Face Puppet (Full Face Control Puppeteering)
- Pré-requisito: aplicar uma voz ao ator com *idle* ou *auto motion*.
- Ativação pelo botão **Face Puppet** na barra de ferramentas; escolha de um perfil em **Face Animation Profile** e de um predefinido em **Full Face Control**.
- Predefinidos citados: `1_Human_Male` e `2_Human_Female` para rostos realistas; outros perfis para personagens cartoon exagerados.
- Movimento do mouse controla as feições. Uma cruz marca a posição neutra.
- Atalhos: **Espaço** inicia/para a pré-visualização e, na gravação, inicia/para a gravação; **Enter** inicia gravação em meia velocidade; **Ctrl+Shift+Espaço** (Windows) ou **Option+Espaço** (Mac) inicia a gravação diretamente.
- O resultado é salvo como **um clipe de movimento** na trilha *Motion Track*.

### 3.4 Lip sync e Lips Editor
- Trilha **Voice** contém o áudio como forma de onda. O botão **Lips** nessa trilha mostra a trilha **Lips**.
- Chaves labiais são criadas com duplo clique nas células da trilha Lips, ou duplo clique no vazio para abrir o painel **Lips Editor**.
- Um retângulo cinza marca o trecho coberto pela sincronização.
- No Lips Editor: escolha do visema e controle **Expressiveness** (intensidade do movimento labial).
- Chaves podem ser arrastadas no roteiro; duplicação pelas ferramentas de edição de dados da timeline.
- Visemas citados na página: **B.M.P, EE, Ih, Ah, Oh, W_OO**. A página diz que EE, Ih, Ah, Oh e W_OO não são afetados pela força de voz nem pelo Auto Motion. A lista pode não ser completa.

### 3.5 Exportação (página de saída)
- Vídeo: **AVI, MPEG-4 e WMV**. MOV é citado para composição no Mac.
- Imagens: **BMP, JPG, TGA e PNG**.
- Sequências com canal alfa: **TGA ou PNG**, para uso em editores de vídeo.
- Resolução: até **4K (3840×2160)** e resolução personalizada.
- A página não informa se essas opções valem para atores 2D ou só para cabeças 3D. Está marcado como **a confirmar**.

### 3.6 Versão de lançamento
- A página oficial do CT8 informa lançamento em **4 de maio de 2016** e cita a inclusão da ferramenta **3D Head Creation** e do motor **Auto Motion**.
- Conclusão para o projeto: o 3D entrou no CT8. Pela leitura, o CT7 e versões anteriores são as referências 2D de fato. Confirmar isso lendo o manual do CT7 com mais profundidade.

### 3.7 Content Manager (CT8)
- Abas por categoria: **Project, Actor, Actor Styles, Actor Elements, Animation, Atmosphere e Scene**. *Actor Styles* e *Atmosphere* são exclusivas do ator 3D, segundo a página.
- Cada categoria tem uma biblioteca **Template** (instalada com o programa) e uma **Custom** (criada pelo usuário).
- Aplicar: arrastar e soltar o template na cena, ou selecionar e clicar em **Apply**.
- **Add** grava o objeto atual da cena na biblioteca Custom da categoria. Se um template personalizado estiver selecionado, ele é sobrescrito.
- Templates personalizados podem ser renomeados.
- Duas visualizações: básica e detalhada, com ordenação por nome, tamanho, tipo ou data de modificação.
- Miniaturas de templates personalizados: **Capture Thumbnail** (captura o estado do quadro atual) ou **Load Thumbnail** (arquivo de imagem).
- Atalho: **F4** (ou fn+F4 no Mac) mostra ou oculta o painel. É o único atalho listado na página.
- A página lida não trata de busca nem de importação. Esses itens do prompt-mestre permanecem sem confirmação.

### 3.8 Voz (CT8)
- Botão **Import Audio** na barra superior. Quatro métodos no painel: **Sound Recorder**, importação de **WAV, MP3, M4A e AIFF**, **Converting Text to Speech** e **Talking Scripts** (ct7Script e CTS).
- Após gerar a voz, escolhe-se o modo de carregamento: **Idle Motion** ou **Auto Motion**.
- A página não descreve motores, vozes, velocidade, tom ou volume do texto para fala. Esses detalhes ficam em subpáginas não lidas.

### 3.9 Máscara de fundo (CT8)
- Botão **Mask Editing** na barra abre o painel **Mask Editor**. Pintam-se as áreas a remover, e **OK** aplica a máscara.
- Dois modos vinculados: **Auto Mode** e **Manual Mode**.
- **Auto Mode:** traços aproximados com **Actor Brush** (contorno do ator) e **Background Brush** (áreas que vazaram para o fundo). **Preview** mostra o fundo quadriculado. **Edge Blur** suaviza serrilhados. Passar para o Manual Mode mantém a máscara atual. Voltar ao Auto Mode descarta a máscara manual.
- Limitações do Auto Mode, segundo a página: contornos complexos e fundos de cor parecida com a do personagem. Detalhes finos exigem o Manual Mode.
- Navegação no editor: **Pan, Zoom In, Zoom Out, Actual Size, Fit to Window e Magnify**.
- Alternativas de entrada: canal alfa predefinido em BMP de 32 bits, TGA ou PNG, ou PNG sem camada de fundo.

### 3.10 Olhos (CT7, Eyeball Transform)
- Seleção: **Left, Right ou Both**. Alvo: **Eyeball - Iris** ou **Eyeball - White**.
- Ajustes: **Move** (posição) e **Scale** (tamanho).
- **Check Eyes:** segurar para comparar com o olho original.
- **Current Eyes:** com a animação pausada, volta o olho ao estado do quadro atual.
- A página não trata de rotação, largura e altura separadas, nem de pálpebras.
- O CT7 tem páginas de cor de íris e de branco do olho, citadas pelo título. Não foram lidas.

### 3.11 Dentes e lábios (CT7)
- Painel **Teeth Settings** (botão na barra), com as seções **Teeth, Throat e Lips**. A página exige aplicar a boca virtual antes.
- **Dentes:** escala em X e Y, **Rotate** (ângulo) e **Color Settings** (brilho, contraste, matiz e saturação).
- **Templates de dentes** em Content Manager > Actor > Template > Teeth, por faixa etária (adulto, criança, bebê) e por alinhamento (bem ou mal alinhados).
- **Lábios:** posição dos cantos esquerdo e direito, para nivelar a linha da boca. **Force to Close** fecha a boca aberta, desde que os pontos de controle labiais estejam corretos.
- Não confirmado: forma, espessura e cor dos lábios; posição dos dentes; controles separados para dentes superiores e inferiores; visibilidade; língua.

### 3.12 Face Puppet (CT7, complemento)
- Os perfis no CT7 se chamam **1_Chuck** e **2_Gwynn**. No CT8, **1_Human_Male** e **2_Human_Female**. A função é a mesma.
- Dois modos de gravação no CT7: **Standard** (botões Preview ou Record e Espaço) e **Shortcut**.
- Nem o CT7 nem o CT8 documentam sensibilidade, suavização nem seleção de regiões.

### 3.13 Auto Motion Settings (CT8)
- Botão **Auto Motion Settings** na barra. **Preview** reproduz; **Apply** aplica. A página não diz onde o Apply grava nem como reutilizar predefinições.
- Edições: a **Standard** mostra só os controles deslizantes. A **Pro** divide o painel em abas **Global** e **Parts**.
- Controles deslizantes (ambas as edições):
  - **Strength:** intensidade do movimento e exagero das expressões.
  - **Threshold:** faixa morta. Só picos e inclinações de áudio fora dela movem o ator.
  - **Smooth:** suaviza as oscilações da amplitude. Indicado para atores mais suaves. Reduzir quando se usa Spring.
  - **Spring:** rebote e amortecimento após um pico de voz.
- Aba **Global** (Pro):
  - **Mode Settings:** Talk ou Listen.
  - **Sample Rate:** quadros entre amostras. Valores menores seguem o caminho original com mais fidelidade.
  - **Smooth Style:** Linear (padrão), Ease Out, Ease Out 2, Ease In, Ease In 2 e Curve.
  - **Spring:** Hard (mais rápido e firme) ou Soft (mais lento e solto).
- Não aparecem no painel: Time Offset, Ping-Pong, amplitude, velocidade e um controle de mistura. A página de marketing cita Time Offset, Motion Curve, Ping-Pong e Blend Motion, mas o painel não os descreve.
- Mistura de movimento por clipe: a página remete a "Blending Motion Clip", que não foi lida.

### 3.14 Partes controladas pelo Auto Motion (CT8)
- **Faciais:** testa (ângulo das sobrancelhas); sobrancelhas (altura vertical); pálpebras superior e inferior (abertura); olhos (movimento horizontal e vertical, dilatação da íris, rotação com posição inicial, direção e velocidade); nariz (asas e franzir); bochechas (subir ou descer); lábios (achatar ou afunilar; bico); mandíbula (abaixar e lateral).
- **Superiores:** ombros (horizontal, vertical, frente e trás); corpo (horizontal, vertical, frente e trás e rotação); cabeça (horizontal, vertical, frente e trás, rotação para a direita e esquerda, inclinação para cima e para baixo e giro horário ou anti-horário).
- Controles por parte: partes de uma direção têm **Strength** de 0 a 100 (pálpebras, asas do nariz, abaixar a mandíbula). Partes de duas direções têm **Strength and Direction** de -100 a 100.
- A página não diz se o comportamento muda entre atores 2D e 3D, nem descreve pescoço nem interruptores por parte.

### 3.15 Timeline (CT8)
- Trilhas, na ordem da página: **Collect Clip (Pro), Transform (Pro), Motion Clip, Transform Body (Pro), Head (Pro), Face (Pro), Eye (Pro), Shoulder (Pro), Voice, Lips, Lip Options, Auto Motion, Physics (só 3D), Music** e exibição de subtrilhas.
- Não existe trilha chamada "Expressões". As expressões ficam na trilha **Face**.
- Reprodução: **Espaço** alterna play e pausa; **vírgula** para. Campo **Current Frame** aceita número de quadro. **Auto Hide Playbar**.
- Zoom: **+** ou **Shift+=** aproxima; **-** afasta. **Actual Size** usa 30 quadros por segundo. **Fit to Window** mostra tudo.
- Barra de unidade de tempo: arrastar para mover ou redimensionar a faixa visível. Cabeçote de reprodução: arrastar para um quadro.
- Marcadores **Playback Range** e **Export Range**: definem o intervalo de reprodução e de exportação de vídeo.
- Chaves: duplo clique em área vazia das trilhas Transform Body, Head, Face, Eye, Shoulder ou Lips. A trilha Voice não está nessa lista. As chaves de transformação usam as ferramentas de transformação à esquerda. O botão Face Puppet grava um clipe de movimento.
- **Collect Clip** (Pro): clicar e arrastar sobre um intervalo.
- Operações de clipe: **Loop** (copiar e colar, só Voice e Motion Clip) e **Repeat** (arrastar a borda direita). **Speed** (arrastar a borda direita) também só em Voice e Motion Clip. O menu **Function** e a "quebra" de clipes são citados, mas não descritos.
- Não descritos: dividir, duplicar e excluir clipes.

### 3.16 Timeline (CT7, referência anterior)
- Lista de trilhas diferente: Transformation, Viseme (Pro), Voice, Lips, Motion Clip, Head, Face, Eye, Shoulder, Auto Motion, Music. O CT7 tinha Viseme como trilha própria. O CT8 não a lista.
- Zoom, reprodução e chaves seguem o mesmo padrão do CT8.

### 3.17 Fundo (CT7)
- Fundo por imagem: abrir o **Content Manager**, aba **Background**, e arrastar um template para a cena.
- Cor sólida: botão **Background Settings** na barra, opção **Actor Only**, e clicar na caixa **Color Selected**. O painel **Select Color** tem a aba **Color Sliders** com RGB. Exemplos citados: RGB (0,0,255) para azul e (0,255,0) para verde.
- A página não explica como importar uma imagem própria, nem cita fundo transparente.
- No CT8 a aba Background não aparece na lista de categorias do Content Manager (ver seção 4).

### 3.18 Calibração de olhos, dentes e língua (CT8, somente 3D)
- Página da seção "Creating a 3D Head". Usa o painel **Contour and Texture Alignment**, com as etapas **Eye** e **Mouth**.
- Controles: **Eyeball Depth** (profundidade do globo), **Teeth and Tongue Depth** e **Teeth and Tongue Rotate**. Não há controles de escala, cor ou visibilidade.
- Fora do escopo 2D. Registrado para evitar confusão com o recurso de dentes do ator 2D.

## 4. Divergências entre o prompt-mestre e a documentação

| Item do prompt | O que a documentação mostra | Tratamento no projeto |
|---|---|---|
| Auto Motion com modos "Talk, Listen e Lip Sync Only" | Categorias são Talk, Sing, Listen, Fun, Dance e Functional. "Lip Sync Only" não aparece na página lida | Registrado como **não confirmado**. Não implementar como modo oficial até confirmação |
| Formatos de entrada incluem WebP | Lista do CT8 não inclui WebP | WebP mantido como extensão do projeto, marcado como **não CT8** |
| Face Puppet grava "dados de animação editáveis" e não "apenas um vídeo" | O CT8 grava um **clipe de movimento** na Motion Track | Requisito mantido: o clipe é dado editável. Granularidade por chave a investigar |
| Face Puppet com sensibilidade, suavidade e seleção de regiões | Não aparecem na página lida | Marcados como **não confirmados** |
| Exportação MP4, WebM, MOV, GIF, WAV | Página mostra AVI, MPEG-4, WMV, BMP, JPG, TGA, PNG | MP4 é o equivalente de MPEG-4. WebM, GIF e WAV não confirmados no CT8 |
| Frame rates 24, 25, 30, 50, 60 FPS | Não apareceram na página de saída lida | Não confirmado. Manter como requisito do prompt |
| Auto Motion aplicável a personagens 2D | Confirmado para os Auto Motions clássicos 2D | Consistente |
| Content Manager com busca e importação | A página CT8 lida cobre abas, bibliotecas, miniaturas e atalho F4. Não cita busca nem importação | Não confirmados |
| Texto para fala com vozes, velocidade, volume e tonalidade | A página CT8 cita o método, sem detalhes dos parâmetros | Parâmetros não confirmados |
| Dentes com posição, visibilidade e controles superiores e inferiores | O CT7 documenta escala, rotação e cor. Não documenta os demais | Parcial |
| Olhos com rotação e pálpebras | O CT7 documenta Move e Scale apenas | Não confirmado |
| Auto Motion com Time Offset, Ping-Pong e Blend Motion | Não aparecem no painel do CT8. Só na página de marketing | Parcial |
| Trilha de expressões | A timeline (CT7) não tem trilha com esse nome. Expressões ficam na trilha Face | Ajustar o nome no projeto |
| Funcionalidades iguais em todas as edições | Parte das ferramentas é Pro: abas Global e Parts, trilhas Head, Face, Eye e Shoulder, Face Key Editor | Definir qual edição é a referência |
| Fundo em abas do Content Manager | A aba Background existe no CT7. A lista de categorias do CT8 não a inclui | Confirmar no CT8 onde fica o fundo |

## 5. Pendências de pesquisa

- **Páginas do CT8 não localizadas pela busca, com a busca em várias formulações:** Mouth Settings, Teeth Settings, Lips Settings, VividEye, Background Settings. Para cada uma, a referência disponível é o CT7 e precisa de confirmação no CT8.
- **PDF oficial do manual** (cdn.reallusion.com): a busca não o retornou, e o acesso direto não é permitido pelo ambiente de pesquisa. O sumário CT8 (`Default.htm`) também não foi aberto.
- **Scene Manager** (CT8): a página lida cobre só o Content Manager.
- **Blending Motion Clip** (CT8), citado pelo painel do Auto Motion.
- **Sensibilidade e suavização do Face Puppet:** não aparecem no CT7 nem no CT8.
- **Texto para fala no CT8:** motor, vozes, velocidade e tom.
- **Partes superiores do Auto Motion em 2D:** a página não diz se se aplicam a atores 2D.
- **Edição de referência:** definir se o alvo é a Standard ou a Pro.
- **Fundo no CT8:** onde ficam a cor sólida e a imagem de fundo, já que a aba Background não aparece na lista de categorias.
- **Vídeos oficiais, tutoriais e artigos acadêmicos** sobre animação facial 2D.

## 6. Itens que não devem ser inventados

Conforme a seção 4 do prompt-mestre, funcionalidades sem evidência documental ficam como **não confirmadas**. Nenhum comportamento foi deduzido por analogia com outros produtos da Reallusion.
