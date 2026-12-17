# O que já foi aprovado ou corrigido

Medido e decidido na primeira VSL feita com a skill (dezembro de 2026, 14 partes, 23min36s). Vale para qualquer cliente; em
conflito com o resto da skill, vale o que está aqui.

## Pedidos da cliente

| Pedido | Como fica |
|---|---|
| Estilo da VSL de referência | `padrao-visual.md`; aprovado na primeira amostra |
| Cores da página do cliente, nenhuma outra | `paleta`; selo, botão e animação também seguem a paleta, mesmo que a página tenha uma arte em outra cor |
| Vídeo de apoio, não foto; quem procura é o editor | Pexels pelo Chrome; foto só de prova, antes e depois ou o que não existe em vídeo |
| O que não existe em vídeo pode vir do Codex ou da página | é ilustração; nunca entra como foto ou resultado de aluna |
| Fala mais rápida | 1,3x (comparou 1,0, 1,2, 1,3 e 1,4x) |
| Fazer em partes de 2 minutos que se conectam | passo 5 do `SKILL.md` |
| Depoimento animado, "grifando a frase que ela fala" | `anima-balao.py` + `"sem_legenda": true` |
| Partes guardadas e o vídeo pronto em pasta separada | passo 6 |

## O que funcionou em cada bloco

| Bloco | Solução |
|---|---|
| Lista do que não resolve | uma imagem por item, X no texto, `negativo` |
| Mecanismo | animação própria do produto: a especialista desenhando na lousa não dá para ver no celular |
| Teste para fazer junto | ilustração com a mão e setas; em 1,3x a instrução corre, avise se for o caso |
| Provas | um balão por aluna, a legenda some; antes e depois com "Resultado individual. Pode variar de pessoa para pessoa." |
| Partes do programa | a mesma lista volta a cada "lembra que eu te falei", com mais um item marcado |
| Aulas | `anima-celular.py` com uma aula real da especialista |
| Preço | comparação riscada, depois a parcela grande sozinha, depois o à vista; aviso do parcelamento legível |
| Chamada | botão igual ao da página, com seta para baixo |
| Garantia | selo na paleta; "quem devolve?" com X, X e certo |
| Fim | cartão parado de 5 s: nome, preço, garantia, botão, registro profissional e aviso de resultado individual |

## Erros que já aconteceram

- **Gagueira escondida:** o Whisper engole "não... não tem" numa palavra só, de 1,5 s. Meça o volume em volta e corte ali.
- **Frase recomeçada:** "reparou no quanto... no que acabou de acontecer". Dois takes, com o corte no silêncio.
- **Miniatura engana:** objeto errado na mão da modelo, goleiro no lugar do atacante, dinheiro de outro país, mensagem em
  inglês na tela do celular, calendário de 2024, mulher escovando os dentes como "cansaço".
- **Peça contraindicada aparecendo como solução:** o que a especialista desaconselha só aparece onde a fala é contra.
- **Texto que não é o dito:** a legenda segue a fala. Corrigir só erro de transcrição, nunca a fala. Dúvida no áudio: aponte o
  minuto e pergunte.
- **Número diferente do roteiro:** deixe na tela o que foi falado e avise, com o minuto.
- **Cartão encostando na legenda:** com 4 itens, `y: 575` e `passo: 172`.
- **Nome ruim na tela:** "quanto custa O CAMINHO" não dizia nada; teste lendo só o texto grande.

## Computador com 8 GB de memória

- Uma montagem por vez e `--paralelo 2`. Com o computador em uso, uma parte de 2 minutos leva de 3 a 10 minutos.
- Comando com mais de 10 minutos vai em segundo plano, com o registro em arquivo. Dormindo, o Mac para a montagem.
- A base em 4K ocupa uns 300 MB por minuto; depois do `decupar`, os `*-pedacos/*.mp4` podem sair.
