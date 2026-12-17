---
name: edicao-vsl
description: Edita VSL vertical do começo ao fim no ritmo de uma VSL de referência medida quadro a quadro. Escolhe os takes, tira as pausas, troca o enquadramento a cada 2 segundos, põe legenda pequena de 1 a 3 palavras, palavras grandes em degradê nas cores da marca, vídeos de apoio (do cliente ou de banco gratuito), prints de alunas, contador, pilares, X e som em -14 LUFS, e entrega o MP4 1080x1920. Use SEMPRE que pedirem "edita a VSL", "edita essa VSL", "edição de VSL", "monta a VSL", "edita no padrão da VSL", "edita o upsell", "edita o vídeo de vendas", "deixa esse vídeo dinâmico", "o que eu preciso gravar para a VSL" ou mandarem a gravação bruta de um vídeo de vendas longo. Para VSL, vem antes da edicao-cortes-turbo, que fica com cortes de Reels e TikTok e com anúncio curto. Não escreve roteiro (criador-vsl-turbo, vsl-master).
---

# Edição de VSL

**Esta skill serve para qualquer cliente e não guarda nada de nenhum.** Cores, regras do produto, preço, registro
profissional, correções de nome e animações próprias ficam na pasta do cliente (`<cliente>/edicao-de-video/`). Antes de
editar, leia o que houver lá; não existe, crie e vá anotando. Aprendeu algo que vale para todo mundo: aqui. Só para um: lá.

As cores são sempre as da marca do cliente, nunca as da referência: campo `paleta` do plano, um `.json` no formato de
`assets/paletas/referencia.json`. Cliente novo: abra a página dele e leia as cores do CSS.

Transforma a gravação bruta de uma especialista numa VSL vertical com o ritmo e o visual de uma VSL de referência
medida quadro a quadro. O programa `scripts/vsl.py` faz o trabalho mecânico. O que decide se fica bom é o seu plano: qual palavra
merece ficar grande, que imagem aparece em cada fala, onde entra a prova.

A referência é modelo de **estilo**. Nenhuma imagem, print, trecho, marca ou número dela entra no vídeo de outra pessoa.

| Leia | Quando |
|---|---|
| `references/padrao-visual.md` | sempre, antes de escrever o plano: o que foi medido e como decidir cada efeito |
| `references/plano.md` | ao escrever o `takes.json` e o `plano.json`: todos os campos, com exemplo |
| `references/aprovado.md` | sempre: o que já foi aprovado ou corrigido, e os erros que já aconteceram |
| `<cliente>/edicao-de-video/` | sempre: paleta, regras do produto e animações do cliente |
| `references/gravacao.md` | a gravação ainda não existe, ou veio num cenário só |

## O que pedir (só o que faltar)

1. A gravação bruta: arquivo ou link do Drive (arquivo grande: skill `drive-video-grande`).
2. De qual produto é e, se houver, o roteiro.
3. Fotos e vídeos da especialista, prints reais de alunas, imagens do produto. Antes de pedir, procure na pasta do
   projeto: quase sempre já existe. Material de um cliente nunca entra no vídeo de outro.

Faltou imagem de apoio: **buscar é trabalho seu**, e é **vídeo, não foto**. Como achar:
`references/padrao-visual.md`, "Onde achar os vídeos de apoio".

## Passo a passo

```bash
V=~/.claude/skills/edicao-vsl/scripts/vsl.py
python3 $V conferir
```

Trabalhe em `~/Movies/edicao-vsl-<produto>/` (pesado demais para a pasta de documentos), com as imagens em `apoio/` e
`provas/`; só o que é entrega vai para a pasta do cliente. O bruto nunca é alterado. Confira o espaço em disco antes: a base ocupa cerca de 300 MB por minuto em 4K.

**1. Transcrever** cada arquivo bruto, em segundo plano se for longo:
`python3 $V transcrever bruto.mp4` gera `bruto.palavras.json` (tempo de cada palavra) e `bruto.roteiro.md` (frases com tempo).

**2. Escolher os takes.** Leia o `.roteiro.md` inteiro com o roteiro original ao lado. Frase repetida: fica a última
versão completa, salvo se outra estiver melhor dita. Saem erro, "de novo", "corta" e voz de alguém fora da câmera.
Um take por bloco do roteiro. No Mac o programa acha o rosto e o queixo sozinho, duas vezes por segundo, e acompanha quem
se mexe. Só se ele avisar que não achou: meça com `python3 $V regua bruto.mp4 --ini 0 --fim 60`, **abra a imagem** e
anote `"rosto": [x, y, queixo]` no take.

Se a pasta tem versões "horizontal" e vertical da mesma fala, pergunte qual usar.

**3. Decupar:** `python3 $V decupar takes.json vsl-base.mp4` junta os takes, tira as pausas, acelera a fala para **1,3x**
(aprovado contra 1,0, 1,2 e 1,4x; `--velocidade 1` = original) e refaz os tempos. Frase que ela começou, parou e recomeçou sai aqui:
divida o take em dois. O Whisper às vezes junta a gagueira numa palavra só: confira pelo volume toda palavra com mais de
1,4 s e toda frase que não faz sentido escrita.

**4. Planejar.** `python3 $V planejar vsl-base.mp4 plano.json` cria o rascunho. Ele só sugere números e palavras de
alerta; o resto é leitura sua. Percorra o `vsl-base.roteiro.md` frase a frase e preencha, seguindo o `padrao-visual.md`:

- **destaques**: 13 a 20 por minuto (medido nas partes aprovadas), curtos, um por ideia
- **apoio**: 15 a 20 por minuto, 1 a 2 s cada, cobrindo metade do vídeo: toda fala que cita algo que dá para mostrar
- **provas e listas**: depoimento, partes do método, preço e passos entram como animação pronta em `apoio` (`plano.md`,
  "Animações prontas"); as `telas` do programa são o caminho simples
- **climas**: preto e branco ou escuro na dor e na confissão
- **segurar**: quando ela mostra um objeto, o quadro para de trocar
- **correcoes**: palavra que a transcrição errou (nome do método, termo da área)

**5. Fazer em partes de cerca de 2 minutos** que se conectam, uma base e um plano por parte (`takes-03.json`,
`base-03.mp4`, `plano-03.json`, `parte-03.mp4`), cortando no fim de uma ideia. A primeira parte serve para aprovar o
estilo. Enquanto a pessoa assiste a uma, faça a próxima; correção pedida passa na frente. Cada parte:
`decupar` → ler o roteiro da base → plano → `montar plano-03.json --paralelo 2` → `medir` → `revisar` → corrigir → entregar.
Em ajuste, mude só o que foi pedido e rode de novo: ele refaz apenas os pedaços que mudaram.

**6. Juntar, depois de aprovado:** `python3 scripts/juntar.py video-pronto/VSL.mp4 parte-01.mp4 parte-02.mp4 ... cartao.mp4`.
Não recomprime a imagem e confere a duração. O vídeo completo vai para uma pasta própria (`video-pronto/`); **as partes
ficam guardadas**, em alta e em versão leve.

## Conferir antes de entregar

```bash
python3 $V medir vsl-editada.mp4        # ritmo, pausas e volume contra a referência
python3 $V revisar plano.json           # um quadro de cada efeito + as legendas escritas
```

1. **Abra a `.folha.jpg` e olhe.** Letra na boca ou nos olhos, rosto cortado, print ilegível, imagem que não combina
   com a fala: nada disso aparece nos números. No teste da skill, as imagens de apoio piscavam e todas as medidas davam OK.
2. Abra as folhas `.revisao*.jpg`: um quadro de **cada** texto, imagem, tela e clima. Confira um por um. Numa amostra que
   não começa do zero, passe o vídeo e `--de`.
3. Leia o `.legendas.txt` inteiro: nome do método, nome próprio e números certos. Erro vai em `correcoes`.
4. Resolva os `AVISO:` do `montar`. "Escreve o que não foi dito" passa só com `"livre": true` e motivo. "Palavra dita que
   não aparece" quer dizer que o `quando` pegou mais palavras do que o texto grande mostra: encurte o `quando`.
5. Trocas abaixo de 20 por minuto quase sempre é falta de imagem de apoio, não de zoom. Se não há material, entregue e
   diga isso, em vez de encher de efeito.
6. **Veja o vídeo de banco em tamanho grande, não só a miniatura.** Já passou objeto
   errado na mão da modelo. Procure também texto em inglês, dinheiro de outro país e marca.
7. Legenda e texto grande não repetem a mesma palavra ao mesmo tempo: o `quando` cobre tudo o que o destaque mostra.
8. Você não ouve o áudio. Diga que mediu volume e pausas e peça que alguém escute a amostra.

## Entrega

Mande pelo chat a versão leve (720x1280, `-crf 25`): link de arquivo em alta pode não abrir no chat. Guarde as duas, em alta
na pasta do cliente e leve em `para-assistir/`. Bot do Telegram só aceita até 50 MB por arquivo: vídeo longo vai em blocos,
e avise que são blocos **antes** de mandar.

Acompanhe com três linhas: o que foi feito, o que faltou de material (com o minuto) e o que você
mudou por conta própria. Print de aluna, número e resultado só entram se forem reais e do produto: se o roteiro cita um
número que você não achou em lugar nenhum, pergunte antes de colocar em letra grande.

## Fora do alcance do programa

- Animação do mecanismo do produto: é própria de cada cliente. A 2D se faz em Python (quadros do Pillow para o ffmpeg, como
  os `anima-*.py`) e fica na pasta dele; a 3D, produza à parte (`hyperframes`, `media-use` ou gerador de vídeo, com o custo aprovado antes)
  e entre com o MP4 em `apoio`.
- Trocar o cenário ou a roupa de quem já gravou: só regravando. Ver `references/gravacao.md`.
- Trilha: o programa mistura e abaixa sob a voz, mas a música tem de ser licenciada e escolhida por alguém.
