# Padrão visual e como decidir

Medido em dezembro de 2026 numa VSL vertical de 47min41s: ritmo e volume no arquivo inteiro; aparência em 1
quadro a cada 2 s no primeiro minuto e 1 a cada 30 s no resto. O áudio foi medido, não ouvido: os efeitos sonoros da
skill são escolha nossa, não cópia.

## Os números

| O quê | Referência | Na skill |
|---|---|---|
| Troca forte de imagem | 1 a cada 2,3 s em média; 33 por minuto até os 20 min, 20 por minuto depois dos 35 | `cadencia: 2.3`; na oferta, `cadencia_por_bloco` com 3.0 |
| Pausa na voz | uma acima de 0,3 s no vídeo inteiro | `decupar` deixa 0,13 s na frase e 0,18 s no ponto |
| Volume | -13,9 LUFS, variação de 2,3 | -14 LUFS automático |

A contagem inclui entrada de texto grande e de imagem. Troca de zoom sozinha, no mesmo cenário, quase não conta: quem
dá movimento é a **imagem de apoio** e a **troca de cenário**.

## Enquadramento

Ela fica sempre perto, alternando plano médio, perto, rosto fechado e rosto muito fechado, em troca seca, sem deslizar. A
troca cai na emenda do corte ou no fim da frase, o que esconde a emenda. Isso é automático. Você só interfere em:

- `segurar`, quando ela mostra placa, prato, print ou movimento com a mão: a ação manda, o quadro espera.
- `zoom_max` no take, se a gravação já é bem fechada ou tem pouca resolução.

## Legenda

Branca, pequena, sem caixa, 1 a 3 palavras, logo abaixo do queixo. Some quando o texto grande diz a mesma fala. Automática.

## Destaques: qual palavra merece

Pergunte: se a pessoa assistir sem som, que palavras contam a história? Na primeira VSL feita com a skill (14 partes) foram 13 a 24
por minuto (nas 6 mais elogiadas: 13 a 18), com menos de 1 s cada. Um por ideia, nunca dois seguidos dizendo o mesmo.

| Fala | `cor` | Exemplo da estrutura |
|---|---|---|
| número, prazo, nome do método, promessa, quem ela é | `forte` | "45 DIAS" / "gente, eu sou" + "NUTRICIONISTA" |
| negação, perda, alerta, erro comum | `negativo` | "NÃO" + "precisa" |
| alívio, conquista, confirmação | `positivo` | "mais famosas" + "DO BRASIL" |
| chamada forte de atenção | `alerta` com clima `roxo` | "ATENÇÃO!" |

- Estrutura: 1 a 3 palavras grandes + até 4 pequenas, escritas à mão, em cima ou embaixo. As duas saem da fala, literais.
- Posição `baixo` é a padrão. `topo` quando há parede lisa acima da cabeça (estante e quadros disputam com a letra).
  `centro` fica um pouco mais alto que `baixo`. Os dois descem sozinhos para não cair no rosto.
- `quando` deve ter só as palavras que o texto mostra. O que ela fala enquanto o texto está no ar aparece como legenda no
  pé da tela.
- `x: true` desenha o X atrás, e só funciona bem por cima de imagem de apoio (na roupa dela ele some): use no que ela **não** vai precisar fazer (dieta, academia, remédio). Poucas vezes.
- `escurecer: true` apaga a cena e deixa só o texto: para a frase mais forte, 2 a 4 vezes por parte de 2 minutos. Não some com
  o clima `escuro`: os dois juntos deixam a tela preta. Cor `alerta` (roxo) sobre cena escurecida também some.

## Imagem de apoio: literal

Na referência, aparece exatamente o que a fala cita: falou de ovo, aparece o prato de ovos; falou de calça, a calça.
Nada de paisagem ou pessoa sorrindo sem motivo.

- 1 a 2 s cada (média 1,5 s em fala de 1,3x), entrando na palavra que cita a coisa.
- 15 a 20 por minuto, cobrindo cerca de metade do vídeo. Enumeração ("academia, dieta, remédio") ganha uma imagem por item.
- A mesma imagem pode voltar em outra parte, com outro `ini`; na mesma parte, não.
- Ordem de preferência: a própria especialista fazendo a coisa, foto ou vídeo real dela ou da aluna (com autorização),
  objeto filmado no celular, banco de imagem, imagem de IA.
- Imagem com texto queimado briga com a legenda: use outra, ou corte o texto com `zoom` (ex.: 1.5) e `foco`.
- Foto antiga, do tempo da dor: combine com clima `pb`.

### Onde achar os vídeos de apoio

Vídeo sempre na frente de foto; foto só quando o vídeo não existe (print, antes e depois, foto antiga da especialista).

1. Vídeos da própria especialista, inclusive de outras aulas, sem legenda queimada no trecho usado.
2. **Pexels**, vídeo em pé: uso comercial liberado, sem crédito. Abra a busca pelo Chrome
   (`pexels.com/search/videos/<termo em inglês>/?orientation=portrait`); fora do navegador o site recusa. Os arquivos
   `videos.pexels.com/video-files/<id>/...1080_1920...mp4` baixam direto.
3. **Mixkit**: só os de "Stock Video Free License". Os de "Restricted License" não servem para venda.

4. Não existe em vídeo (uma região do corpo, um processo interno): imagem em pé pelo Codex da assinatura, com as imagens já
   aprovadas do cliente como referência de estilo (`codex exec ... "pedido" -i ref.jpg`, o pedido antes do `-i`), e
   `"aproxima": 0.25` no plano para ela se mover. É ilustração: nunca entra como foto ou resultado de aluna.

Olhe 4 quadros de cada vídeo antes de usar. Fora: marca aparecendo, post ou rosto de terceiro em tela de celular, gente
de lingerie em pose sensual, qualquer imagem que pareça aluna ou resultado do método. Nunca use vídeo de outro cliente que
esteja nos Downloads. Guarde o número do Pexels no nome do arquivo (`px-7802047.mp4`).

## Telas no fundo da marca

- **prova**: o print ocupa o centro, o sublinhado corre na frase que importa e a seta aponta. Fica uns 4 s, tempo de ler.
  Só print real. Esconda sobrenome, telefone e foto de quem não autorizou. **Preferida:** `anima-balao.py`, o
  print como balão, com marca-texto passando na frase na hora em que ela é lida.
- **contador**: número subindo. Só número verdadeiro e com fonte.
- **pilar**: cada parte do método, sempre com o mesmo desenho, para a pessoa contar junto. Ponha um ícone ou foto no
  `arquivo`: sem imagem, a tela fica vazia.

## Climas

- `pb`: lembrança ruim, confissão, "eu também passei por isso".
- `escuro`: a frase mais pesada da dor.
- `camera`: bastidor, "vou te mostrar uma coisa que ninguém mostra".
- `roxo`: alerta.

Curtos, de 2 a 6 s. O vídeo volta ao normal quando a fala vira esperança: o contraste é o efeito.

## O ritmo muda por bloco

| Bloco | Como editar |
|---|---|
| Gancho (0 a 1 min) | o mais rápido: texto grande logo na primeira frase, apoio quase seguido, cenário mudando |
| Dor e história | rápido, com `pb` e foto antiga |
| Mecanismo | mais imagem explicando: animação, objeto em cena, X no que não funciona |
| Provas | telas da marca, uma atrás da outra, com a fala dela entre elas |
| Método | `pilar` a cada parte |
| Oferta e garantia | mais calmo (`cadencia` 3.0), texto grande em preço, prazo e bônus |
| Chamada final | cor forte no "clica no botão", quadro mais parado |
