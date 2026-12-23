# Revisão de segurança — 23/12/2026

Escopo: revisão de código local da versão baseada no commit publicado d084adf; entradas de arquivos, pacote de personagens, recuperação, execução do FFmpeg, mensagens de interface, consumo de recursos. Não é auditoria independente, varredura CVE completa nem certificação de segurança.

## Achados e tratamento

| Achado | Impacto | Tratamento nesta etapa |
|---|---|---|
| O diretório central ZIP era lido pelo ZipFile antes do limite de número de entradas | Exaustão de RAM com pacote hostil | Pré-verificação em um único descritor: tamanho total, EOCD, 512 entradas, 1 MiB de diretório, sem ZIP64/multivolume; apenas ZIP armazenado/deflate. Leitor compartilhado também pela listagem da biblioteca e recuperação. Mantidos limites de bytes descompactados, nomes permitidos, entradas duplicadas e criptografadas. |
| Pillow detectava formato com todos os plugins habilitados antes de recusar formatos fora do escopo | Superfície desnecessária de parsers nativos | Lista permitida PNG/JPEG/BMP/WebP desde Image.open, teto de dimensões antes de load; orientação EXIF usada sem cópia completa dos pixels; evita decodificação duplicada na inspeção. |
| Número de camadas de metadados só recebia limite indireto pelo JSON em disco | Alto custo de geração de widgets e modelos | Limite de 2048 camadas na leitura e importação, 510 origens no carregamento, conforme os limites do escritor. |
| 18 mil segmentos poderiam criar 18 mil QComboBox | Exaustão local de memória/UI pelo conteúdo da voz | Modelo virtual, delegate cria editor apenas durante edição; recuperação e projeto mantêm os mesmos dados. |
| Textos vindos de nome, tag, erro de leitura ou caminho eram interpretados como rich text por QLabel/QMessageBox em alguns pontos | Injeção visual/conteúdo interpretado indesejado | Texto simples explícito em mensagens de erro, biblioteca, roteiro/direção e status de áudio. |
| FFmpeg autodetectava a entrada WAV e o PATH no Windows podia encontrar executável no diretório corrente | Superfície de demuxing e execução de binário não confiável | Força formato WAV e protocolos locais file/pipe; exige .exe no Windows e não aceita autodetecção na pasta corrente; opção ANIMAFACE_FFMPEG é configuração explícita de confiança. Erro lê apenas a cauda do log em vez do arquivo completo. |
| Validação WAV copiava todos os frames de uma vez | Pico de RAM no salvamento/recuperação | Verificação PCM em blocos limitados, sem alterar hash, duração ou dados. |

Verificações positivas preservadas: carregamento sem extração de ZIP; validação de IDs/rig/recorte, limites de áudio e recursos, gravação atômica, locks das sessões de recuperação, comparação SHA-256 do áudio, subprocesso FFmpeg com lista de argumentos sem shell, arquivos temporários exclusivos. Não foi encontrada chamada de eval/pickle/shell=True nem endpoint remoto na trilha principal analisada. Não implica inexistência de vulnerabilidades.

Referências técnicas: [Pillow — Security](https://pillow.readthedocs.io/en/stable/handbook/security.html) (allowlist, limites e isolamento de parsers); [FFmpeg — AVFormatContext](https://www.ffmpeg.org/doxygen/7.1/structAVFormatContext.html) (protocol whitelist). A leitura de arquivos desconhecidos continua usando bibliotecas nativas; as proteções de aplicação não constituem sandbox.

## Dependências e risco residual

Ambiente de teste: Python 3.12.16, Pillow 13.0.0, PySide6 6.12.1, numpy 2.3.5, scipy 1.17.0. `python -m pip check` executado, sem conflitos de requisitos. Pip-audit e Bandit não estão instalados; não houve varredura completa de CVEs, SBOM, SAST automatizada ou pen test. Não foram adicionadas bibliotecas. A distribuição precisa fixar versões/hashes por plataforma, revisar avisos de segurança da cadeia nativa/FFmpeg/Vosk/PocketSphinx, validar licenças opcionais e usar binários/modelos provenientes de fontes confiáveis. A opção portuguesa GPL continua pendente de decisão de distribuição. Não foi verificada proteção contra atacante com acesso de escrita à pasta do usuário ou PATH; pacote/recovery não têm assinatura ou criptografia, por decisão de manter formato aberto e armazenamento local. A exportação de origem e os pacotes preservam literalmente os bytes originais, incluindo eventuais metadados EXIF/GPS; não compartilhar origens privadas sem revisão. Não há garantia contra mídia maliciosa explorando vulnerabilidade de biblioteca nativa ou queda de energia. Windows 10/11, sandboxing dos decodificadores e testes de segurança nesses hosts permanecem pendentes.
