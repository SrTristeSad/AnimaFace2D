# Roteiro

Ordem das etapas conforme a seção 34 do prompt-mestre. Cada etapa tem um critério de saída. Nenhuma etapa está concluída sem o critério cumprido e registrado em `DEVELOPMENT_STATUS.md`.

| Etapa | Nome | Estado | Critério de saída |
|---|---|---|---|
| 0 | Pesquisa e preparação | **Concluída com pendências** | Documentação criada, referência catalogada, tecnologia proposta, matriz iniciada |
| 1 | Fundação | **Concluída com pendências** | Janela principal abre; projeto cria, salva e reabre um arquivo vazio; testes básicos passam |
| 2 | Editor de imagens | **Em andamento; máscara manual funcionando** | Importa PNG, JPEG, BMP; aplica transformações não destrutivas; zoom e deslocamento |
| 3 | Editor facial | **Parcial; fitting manual funcional** | Pontos editáveis; contornos; seleção; malha gerada; diagnóstico visual |
| 4 | Motor de deformação | **Parcial; CPU com malha e prévia** | Triangulação, deformação, pesos, restrições; benchmark registrado; decisão de TD-003 |
| 5 | Composição facial | **Implementação básica testada; qualidade visual pendente** | Olhos, íris, pupila, pálpebras, boca, dentes, língua, máscaras |
| 6 | Expressões e movimentos | Pendente | Parâmetros faciais; expressões; piscadas; cabeça; ombros; repouso |
| 7 | Áudio | **Parcial; WAV e prévia Qt** | Importa, reproduz, mostra forma de onda, grava, sincroniza com o relógio |
| 8 | Lip sync | **Parcial; reconhecimento local EN-US e editor de teste** | Visemas gerados; movimento labial aplicado; Lips Editor; correções manuais |
| 9 | Timeline | Pendente | Trilhas, chaves, clipes, edição temporal, curvas, sincronização com o palco |
| 10 | Face Puppet | Pendente | Controle pelo mouse; gravação como clipe; combinação com animações |
| 11 | Auto Motion | Pendente | Análise acústica; perfis; movimentos automáticos; integração com a timeline |
| 12 | Content Manager | **Biblioteca de personagens e inventário testados; categorias adicionais pendentes** | Categorias, miniaturas, biblioteca, recursos reutilizáveis |
| 13 | Exportação | Pendente | Quadros, sequência PNG, vídeo sincronizado, transparência quando suportada |
| 14 | Auditoria de equivalência | Pendente | Cada ferramenta comparada com a documentação; lacunas registradas; desempenho medido; build Windows |

## Etapa 1: o que foi entregue e o que ficou de fora

Critérios de saída da Etapa 1 (conforme a tabela acima):

- [x] Janela principal abre (`python -m animaface2d`).
- [x] Cria, salva e reabre um projeto vazio, sem perda de dados.
- [x] Testes básicos passam (46 testes).

Itens da seção 34 do prompt-mestre que **não** foram entregues na Etapa 1:

- [ ] Organização inicial dos painéis. A janela tem só o palco de texto.
- [x] Gerenciamento local de imagens e voz incorporadas; biblioteca de personagens portáteis (23/12/2026).
- [ ] Configuração de compilação para Windows (PyInstaller). Fica para a Etapa 14.
- [x] Salvamento automático e recuperação de falhas (PROJECT_SPEC, seção 29); testados em Linux, homologação Windows pendente.
- [ ] Lista de projetos recentes.
- [x] Registro de erros em arquivo (TD-015). Entregue na Etapa 2, com o registro das falhas da interface e do gancho de exceções inesperadas.
- [ ] Desfazer e refazer (ainda sem operações de edição para desfazer).

## Etapa 2: o que está pronto e o que falta

Pronto:
- [x] Importação de PNG, JPEG, BMP e WebP.
- [x] Imagem de origem guardada no projeto (formato v2).
- [x] Ajustes não destrutivos com painel: escala, rotação, espelho, brilho, contraste, saturação e opacidade.
- [x] Recorte interativo na interface.
- [x] Lista de camadas com seleção da camada ativa.
- [x] Desfazer e refazer para ajustes, recorte e importação.
- [x] Exibição com zoom e deslocamento.

Falta para fechar a etapa:
- [x] Editor manual de máscaras com esconder/restaurar, opacidade, tamanho e histórico. Falta auto máscara e suavidade de borda.

## Próxima etapa

**Etapas 5/7/8:** composição inicial e sincronização labial demonstradas. Priorizar ajuste de qualidade em imagens reais, idioma português, armazenamento da trilha e áudio/microfone, expressões e integração timeline. Máscara automática e borda suave permanecem pendentes.

As pendências de pesquisa de `CRAZYTALK_REFERENCE.md`, seção 5, continuam em paralelo. Só bloqueiam a Etapa 2 o que afeta a estrutura de máscara.
