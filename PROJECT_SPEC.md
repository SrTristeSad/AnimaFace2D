# Especificação do projeto

Resumo operacional do prompt-mestre. O prompt completo é a referência de autoridade. Em caso de conflito, prevalece o prompt-mestre, e a divergência deve ser registrada em `CRAZYTALK_REFERENCE.md` ou em `TECH_DECISIONS.md`.

## Objetivo

Software desktop de animação facial 2D que transforma uma imagem estática (fotografia, ilustração ou desenho) em um personagem capaz de falar, piscar, mover os olhos, mudar de expressão, movimentar a cabeça e reagir a áudio.

Nome provisório: **AnimaFace2D**. O nome definitivo depende da Fase B.

## Referência funcional

CrazyTalk 8, da Reallusion, apenas no recorte 2D. Não há autorização para reproduzir código, recursos gráficos ou pacotes proprietários.

## Fases

| Fase | Escopo | Estado |
|---|---|---|
| A | Reprodução funcional do recorte 2D do CrazyTalk 8 | Em andamento (Etapa 0) |
| B | Identidade própria, nome definitivo, modernização | Bloqueada. Exige aprovação |
| C | Expansão autoral | Bloqueada. Exige autorização |

Nenhuma etapa da fase B ou C é iniciada sem autorização explícita do responsável.

## Restrições

- Exclusivamente 2D. Sem malhas, modelos, blendshapes ou personagens 3D. Sem reconstrução tridimensional de rostos.
- Sem geração de vídeo quadro a quadro por IA generativa como mecanismo principal.
- Sem dependência obrigatória de nuvem ou de internet.
- Sem Rust.
- Sem Docker como requisito de instalação.
- Sem código proprietário da Reallusion.

## Plataforma

- Alvo principal: Windows 10 e versões posteriores.
- Distribuição sem exigir que o usuário instale ambiente de desenvolvimento.

## Critério de conclusão da fase A

O projeto só é considerado concluído quando o fluxo de 25 passos da seção 36 do prompt-mestre puder ser executado do início ao fim, e todas as funcionalidades 2D confirmadas em `FEATURE_PARITY.md` estiverem implementadas ou com limitação documentada e aprovada.

Resumo do fluxo: abrir o programa, criar projeto, importar imagem, ajustar, configurar pontos, malha, olhos, boca, dentes, máscaras, expressões, importar áudio, gerar lip sync, corrigir visemas, aplicar movimentos automáticos, gravar Face Puppet, editar na timeline, adicionar música, configurar cenário, reproduzir, salvar, fechar, reabrir sem perda, exportar vídeo sincronizado e exportar sequência de imagens.

## Requisitos por área

As áreas seguem as seções do prompt-mestre: criação de personagem, processamento de imagem, pontos faciais, malha, cabeça, olhos, boca, dentes, máscaras, expressões, áudio, lip sync, Lips Editor, Text to Speech, Auto Motion, Face Puppet, motor de animação, timeline, Content Manager, cenário, projeto, desfazer e refazer, exportação, desempenho, testes e distribuição.

Detalhes e estados de cada requisito estão em `FEATURE_PARITY.md`.

## Princípios de trabalho

- A referência é a documentação verificada, não suposição.
- Funcionalidade sem botão funcional não conta como entregue.
- Erros não são escondidos. Correções começam pela causa.
- Desempenho só é declarado quando medido.
- Testes só são declarados aprovados quando executados.
