# AnimaFace2D (nome provisório)

Software desktop de animação facial 2D. Transforma uma imagem estática, como fotografia, ilustração ou desenho, em um personagem que fala, pisca, move os olhos, muda de expressão, movimenta a cabeça e reage a áudio.

Referência funcional: CrazyTalk 8 (Reallusion), apenas no recorte 2D. O projeto não usa código, recursos gráficos ou pacotes proprietários da Reallusion.

## Interface Lua / C++ — prévia 0.2.0

Novo aplicativo desktop com LÖVE 11.5 e motor C++ independente, sem Python no runtime. Encaixe orientado por regiões, alças de transformação, ajuste fino opcional e prévia facial. Consulte [desktop/README.md](desktop/README.md) para execução e limites reais da migração. O código anterior continua preservado para evitar perda de funcionalidades enquanto a paridade da interface Lua é construída.

## Estado (edição legada)

**Recuperação + primeiro núcleo facial (23/12/2026).** O programa preserva o editor de imagens, corrige falhas de recorte/salvamento, permite editar máscara manual e configurar pontos faciais, com malha e prévia real da deformação 2D. Agora há composição virtual e bancada de lip-sync para WAV PCM com reconhecimento fonético local opcional. Timeline, gravação, PT-BR experimental, movimentos, clipes, Direção Facial e exportação local estão implementados; a homologação em Windows e com fala natural continua pendente. Não está pronto para venda. Consulte `DEVELOPMENT_STATUS.md` e `AUDIT_2026-12-23.md`.

### Como testar os recursos novos
1. Importe uma foto frontal ou desenho com Ctrl+I.
2. Projeto > Editar máscara (Ctrl+Shift+M): oculte/restaure partes, ajuste o pincel e aplique. O original não é alterado.
3. Projeto > Configurar rosto (Ctrl+Shift+F): arraste cada guia aos detalhes do rosto (não há reconhecimento automático). Teste os controles na prévia de deformação e salve a configuração.
4. Salve o projeto e reabra; os pontos e máscara persistem. As poses de teste não são uma animação gravada.
5. No fitting, clique em Olhos e boca virtuais para ativar componentes, configurar cores e tamanhos. Teste olhar, mandíbula e formas labiais.
6. Para reconhecimento fonético, instale `pip install -e ".[lipsync]"`. Abra Testar lip-sync, importe WAV PCM (até 180 s), corrija visemas na tabela e teste a prévia. O modelo padrão desse extra é EN-US; use a opção PT-BR descrita abaixo. A trilha pode ser aplicada à timeline.
7. Ctrl+Z/Ctrl+Shift+Z desfaz/refaz a configuração/máscara aplicada.

A prévia facial usa 512 px, fitting 768 px; os dados são normalizados na origem e o render do motor suporta resolução original com os ajustes existentes. Fotos/cartoon exigem ajuste manual; os componentes virtuais são vetoriais e não fotorealistas.

## Executar em modo de desenvolvimento

Requer Python 3.12 ou superior e compilador C++17 (Visual Studio Build Tools com desenvolvimento desktop C++ no Windows, GCC/Clang no Linux/macOS). O comando pip compila a extensão nativa. Para um checkout já preparado: `python setup.py build_ext --inplace`. A instalação distribuída inclui o núcleo nativo; a referência Python serve para desenvolvimento.

```
python -m venv .venv
.venv\Scripts\activate            (Windows)
source .venv/bin/activate          (Linux ou macOS)
pip install -e ".[dev]"
python -m animaface2d
pytest
```

Este caminho é para quem desenvolve. A distribuição para usuários finais, sem ambiente de desenvolvimento, está prevista para a Etapa 14.

## Restrições

- Exclusivamente 2D.
- Sem Rust.
- Sem Docker como requisito.
- Funciona offline.

## Documentação

| Arquivo | Conteúdo |
|---|---|
| `PROJECT_SPEC.md` | Especificação resumida e critérios de conclusão |
| `AGENTS.md` | Regras para agentes e colaboradores |
| `CRAZYTALK_REFERENCE.md` | O que foi verificado na documentação do CrazyTalk 8 e o que falta |
| `FEATURE_PARITY.md` | Matriz de equivalência funcional |
| `ARCHITECTURE.md` | Camadas, módulos e fluxo de dados |
| `TECH_DECISIONS.md` | Decisões técnicas e avaliação de projetos existentes |
| `ROADMAP.md` | Etapas e critérios de saída |
| `DEVELOPMENT_STATUS.md` | Progresso atual |
| `TESTING.md` | Plano de testes e registro de execuções |
| `CHANGELOG.md` | Histórico de mudanças |
| `THIRD_PARTY_NOTICES.md` | Licenças de terceiros |

## Fases

1. **Fase A:** reprodução funcional do recorte 2D do CrazyTalk 8. Em andamento.
2. **Fase B:** identidade própria. Bloqueada até aprovação.
3. **Fase C:** expansão autoral. Bloqueada até autorização.

## Licença

Ainda não definida. Um arquivo `LICENSE` será criado após a decisão do responsável pelo projeto.

## Voz e timeline (desenvolvimento)

Configure a face e aplique o rig. No painel inferior, use **Voz / gravar…**. Para inglês: `pip install -e .[lipsync]`. Para a opção experimental de português: `pip install -e .[portuguese]`, obtenha [vosk-model-small-pt-0.3](https://alphacephei.com/vosk/models) e extraia uma vez; escolha sua pasta no diálogo ou configure ANIMAFACE_PT_MODEL. Após a instalação, não há chamadas de rede. A fonemização é aproximada dentro das palavras; modelo leve pode omitir palavras. Revise visemas na tabela e use na timeline. Duplo clique nas trilhas de visemas/expressões/movimentos edita chaves; o painel oferece copiar/colar, zoom, FPS e intensidade. Salve o .af2d para incorporar a voz. WAV PCM até 180 s; gravação e áudio em Windows precisam de homologação. A opção de português contém dependências GPL para testes, não empacotar comercialmente sem revisão de licenças.

### Comportamento e expressões

Na importação de voz, escolha Falar, Escutar (sem modelo fonético) ou Apenas Lip-sync. Para PT-BR, insira opcionalmente o roteiro para restringir o vocabulário de um modelo Vosk dinâmico; palavras não reconhecidas não são inventadas. Clique Reanalisar para testar outra configuração. Na timeline, ajuste o modo, movimento automático e biblioteca de expressões/movimentos. O perfil de voz, modo e configurações novos são gravados no .af2d v6; projetos anteriores são lidos. Modo Apenas Lip-sync desliga a camada automática, não as chaves manuais. O reconhecimento e os tempos fonéticos ainda exigem revisão em fala natural.

### Clipes e exportação

Na timeline, **Voz / gravar…** acrescenta o próximo WAV ao personagem da timeline. **Clipes de voz…** (ou duplo clique na voz) move, divide no cursor, duplica, recorta ou remove. A voz é exclusiva por instante, sem sobreposição, e o banco PCM estéreo 48 kHz mantém os dados originais recortados; limite fonte/timeline 180 s. A biblioteca insere movimento independente (ou chaves) e **Clipes de movimento…** edita posição/duração/intensidade. Modo de comportamento é global. Formato .af2d v7 quando há clipes.

**Arquivo → Exportar PNG / sequência / MP4…**: selecione o personagem/camada ativa, formato, dimensões, FPS e fundo. PNG usa o tempo do cursor, sequência cria pasta nova com frame_000001.png etc., MP4 requer FFmpeg local com libx264/AAC no PATH ou ANIMAFACE_FFMPEG. MP4 não suporta fundo transparente; dimensões pares. Todos usam máscara, malha e ajustes existentes e preservam a proporção no canvas. Sem outro personagem na mesma saída. Exporte MP4 offline; nenhum binário FFmpeg incluído.


### Direção Facial
- Com voz na timeline, arraste um intervalo na faixa **Direção facial** ou clique **Direção Facial…**; escolha atuação, intensidade e fade em segundos. Duplo clique na marcação para editar/remover.
- Na importação ou **Reanalisar voz**, abra **Roteiro…** e escreva, por exemplo, `[feliz:0.8] Olá! [triste] Preciso partir.` Em PT-BR com modelo local, as marcações seguem os tempos das palavras reconhecidas. Os colchetes não entram no reconhecimento. Para risadas/suspiros ou tempos exatos, use `[risada:0.8@2.0-3.0~0.15]` (início-fim, fade opcional).
- Na timeline, o botão **Roteiro…** edita a lista das marcações com tempos explícitos. Não reconhece novamente a voz; para isso, use Reanalisar. O texto associado a cada marca aplicada é salvo, não o roteiro original completo nem as marcações não alinhadas. Estimativa proporcional é opcional e identificada; revise a duração.
- Treze atuações: neutro, feliz, triste, raiva, medo, surpresa, nojo, risada, suspiro, sussurro, grito, sarcasmo e chorando. São poses/gestos originais, não síntese de voz nem alteração do áudio. A direção preserva abertura, arredondamento e largura labial durante articulação/coarticulação. Em Escutar não abre a mandíbula; no modo Apenas Lip-sync, marcações explícitas continuam atuando como edição manual.
- Marcações sem sobreposição, até 512, movem-se com os trechos dos clipes de voz; marcações em lacunas permanecem no tempo absoluto. Se uma edição causar conflito, ajuste os intervalos. A prévia e a exportação usam a mesma pose. Formato v8 somente quando houver marcações, leitura v1–v7 preservada.

### Biblioteca e recursos
Em **Projeto → Biblioteca de personagens…** (F4), guarde a camada com rosto configurado e dê um nome. O pacote .afchar contém a imagem original, recorte, máscara, rig e aparência; não contém áudio, visemas ou timeline. Busque, visualize, renomeie, importe ou exporte pacotes; **Adicionar ao projeto** cria uma nova camada editável. Origens idênticas são compartilhadas; excluir o item externo da biblioteca não afeta projetos. A prévia é da camada estática com seus ajustes.
Em **Projeto → Gerenciar recursos…**, veja imagens e WAV incorporados, tamanho e referências. Exporte a imagem original ou o áudio montado da timeline. Substituir uma imagem exige as mesmas dimensões (mantém máscara, recorte e rig), atualiza todas as camadas que a usam e permite desfazer. Remover não utilizados não toca em recursos referenciados. O painel Camadas permite duplicar o personagem sem duplicar os bytes.

### Salvamento automático e recuperação
A cada 30 segundos, alterações já aplicadas são salvas em uma cópia separada local, inclusive em projetos sem arquivo. **Arquivo → Criar cópia de recuperação agora** permite iniciar um checkpoint manual. O original não é alterado, e a marca de alteração não salva permanece até Salvar/Salvar como. A gravação é feita em segundo plano; se falhar, a última cópia concluída fica preservada. Na próxima abertura, o programa oferece cópias de sessões interrompidas; também é possível abrir **Arquivo → Recuperar projetos…**. Recuperar abre um projeto sem caminho, para salvar explicitamente com outro nome se desejado. Sessões abertas em outro processo não aparecem; apagar cópias antigas exige confirmação. O histórico de desfazer/refazer e alterações ainda não aplicadas em diálogos não são armazenados. Pode haver perda das alterações desde o último checkpoint; desligamento físico e Windows ainda não homologados.
Dados locais: Windows: `%LOCALAPPDATA%\AnimaFace2D`; outros sistemas: `~/.animaface2d`. Subpastas `characters` e `recovery`. Para redirecionar, configure `ANIMAFACE2D_DATA_DIR`. Não há serviço externo. Projetos .af2d continuam compatíveis com v1–v8.

### Interface e desempenho
Use a barra de ferramentas para abrir, salvar, importar, configurar rosto/máscara, abrir biblioteca, recursos e exportação. Painéis podem ser redimensionados/ocultados pelo menu Exibir; ajustes têm rolagem em janelas menores. Na bancada de lip-sync, dê duplo clique na coluna Visema para escolher a forma labial (editor criado sob demanda). A timeline pausa o timer quando não há reprodução e preserva o tamanho visual do personagem ao alternar para a prévia animada. Os caches de prévia e de origem são limitados; origens muito grandes podem ser decodificadas novamente. A exportação continua usando a resolução original. Veja TESTING.md para resultados e SECURITY_REVIEW_2026-12-23.md para a revisão local, limites de arquivo e pendências de segurança/distribuição.

## Instalador Windows de avaliação
Consulte [WINDOWS_DISTRIBUTION.md](WINDOWS_DISTRIBUTION.md) e o workflow [Windows QA](.github/workflows/windows.yml). O artefato será disponibilizado na execução apenas se a build, a instalação e o smoke test passarem. Não é uma release comercial homologada. eSpeak NG e FFmpeg são executáveis externos instalados separadamente.

**Build de avaliação gerada em 23/12/2026:** [ZIP do instalador Windows x64](https://github.com/SrTristeSad/AnimaFace2D/actions/runs/51246755284/artifacts/17627057974) e [execução com evidências](https://github.com/SrTristeSad/AnimaFace2D/actions/runs/51246755284). 649 testes passaram em cada Windows Server; ainda não é homologação em Windows 10/11 cliente.
