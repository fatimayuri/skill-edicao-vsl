# Edição de VSL com o Claude Code

Skill que edita um vídeo de vendas vertical do começo ao fim. Você manda a gravação bruta; ela escolhe os melhores trechos,
tira as pausas, acelera a fala, troca o enquadramento, põe legenda, palavras grandes, vídeos de apoio e provas, e entrega o
MP4 1080x1920 pronto, com o volume ajustado.

## Instalar

Precisa do [Claude Code](https://claude.com/claude-code). O jeito mais fácil é pedir a ele:

> Instala a skill de https://github.com/fatimayuri/skill-edicao-vsl e confere se falta alguma coisa

Ou no terminal:

```bash
git clone https://github.com/fatimayuri/skill-edicao-vsl.git ~/.claude/skills/edicao-vsl
python3 ~/.claude/skills/edicao-vsl/scripts/vsl.py conferir
```

O `conferir` diz o que falta instalar (ffmpeg, Pillow, numpy e faster-whisper) e com qual comando. Foi feita e testada só em
Mac; em outro sistema, o rosto precisa ser marcado à mão.

## Usar

No Claude Code, escreva "edita essa VSL" e diga onde está a gravação. Tenha em mãos:

- a gravação na vertical, de preferência em 4K
- a página ou as cores da marca
- prints reais de clientes, com autorização

Ela trabalha em partes de 2 minutos: você assiste, pede correção e, no fim, ela junta tudo.

## O que tem dentro

| Arquivo | Para quê |
|---|---|
| `SKILL.md` | o passo a passo que o Claude segue |
| `references/` | o padrão visual, os campos do plano, as regras aprovadas e o que pedir na gravação |
| `scripts/` | o editor (`vsl.py`), as animações e a junção das partes |
| `assets/` | fontes livres (licenças na pasta), efeitos sonoros e um exemplo de paleta |

Vídeos do Pexels seguem a licença do Pexels. Cores, regras e provas de cada cliente ficam na pasta dele, nunca aqui.
