# caption-pop

[English](README.md) · Português (Brasil)

Legendas animadas no estilo karaokê, palavra por palavra, para vídeos
verticais — a partir de um arquivo `.srt`, sem dependências.

O `caption-pop` converte legendas SRT em legendas ASS que destacam cada
palavra conforme ela é falada. O tamanho e a posição das legendas são
ajustados para YouTube Shorts, Instagram Reels e TikTok (1080×1920, com
margens que evitam a área dos botões e da descrição de cada plataforma).

O projeto nasceu durante a produção de *Luna e Pip*, uma série animada
de um minuto em português do Brasil. Todos os episódios precisavam do
mesmo estilo de legenda. A ferramenta serve para quem publica vídeos
curtos com legendas, especialmente em idiomas pouco atendidos pelas
ferramentas comerciais.

## Instalação

```bash
pip install caption-pop
```

Ou execute diretamente a partir de um clone do repositório (Python 3.10+):

```bash
PYTHONPATH=src python -m caption_pop.cli examples/example.srt -o captions.ass
```

## Uso

```bash
caption-pop episode.srt -o episode.ass --preset shorts
caption-pop episode.srt -o episode.ass --preset tiktok --highlight "#00E5FF"
```

Depois, incorpore as legendas ao vídeo com o FFmpeg:

```bash
ffmpeg -i episode.mp4 -vf "ass=episode.ass" -c:a copy episode-captioned.mp4
```

### Predefinições

| Predefinição | Resolução | Observações |
| --- | --- | --- |
| `shorts` | 1080×1920 | Margens de segurança para YouTube Shorts (padrão) |
| `reels` | 1080×1920 | Margens de segurança para Instagram Reels |
| `tiktok` | 1080×1920 | Margens de segurança para o TikTok |
| `square` | 1080×1080 | Vídeo quadrado para o feed |
| `landscape` | 1920×1080 | Formato horizontal para YouTube (16:9) |

### Opções

- `--font`, `--font-size` — fonte e tamanho
- `--primary` — cor das palavras que ainda não foram faladas (`#RRGGBB`)
- `--highlight` — cor da palavra que está sendo falada
- `--outline` — cor do contorno

### Como biblioteca

```python
from caption_pop import convert_srt_to_ass

ass = convert_srt_to_ass(open("episode.srt").read(), preset="reels")
```

## Como funciona

A duração de cada trecho da legenda é dividida entre as palavras de acordo
com o comprimento de cada uma. Esses tempos são gravados no formato karaokê
`\k` do ASS. Palavras mais longas recebem mais tempo, o que acompanha a
fala natural melhor do que uma divisão uniforme, sem precisar de marcações
de tempo por palavra fornecidas por um sistema de reconhecimento de fala.

## Próximos passos

- [ ] Aceitar marcações de tempo por palavra (JSON do Whisper) para sincronização exata
- [ ] Quebrar a legenda em duas linhas com limite configurável de caracteres por linha
- [ ] Criar uma galeria de predefinições com imagens de prévia
- [ ] Aceitar arquivos WebVTT
- [ ] Separar palavras sem quebrar emojis

## Como contribuir

Relatos de problemas e pull requests são bem-vindos — consulte
[CONTRIBUTING.md](CONTRIBUTING.md) (em inglês). Para começar, você pode sugerir
uma predefinição, traduzir este README ou adicionar um teste com um arquivo
SRT real que não seja interpretado corretamente.

## Licença

[MIT](LICENSE)
