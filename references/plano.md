# takes.json e plano.json

Caminhos valem a partir da pasta do arquivo `.json`. Tempo aceita segundos (`75.5`) ou `1:15.5`.

## takes.json: o que fica do bruto, na ordem final

```json
[
 {"arquivo": "bruto/gancho.mov", "ini": "0:12.4", "fim": "1:03", "bloco": "gancho"},
 {"arquivo": "bruto/cozinha.mov", "ini": 5, "fim": "6:40", "bloco": "dor", "zoom_max": 1.4}
]
```

| Campo | O que é |
|---|---|
| `rosto` | normalmente não precisa: o Mac acha sozinho. Sem detecção, `[x, y, queixo]` de 0 a 1, lidos na folha do comando `regua` (laranja = x, azul = y); x e y = meio do rosto |
| `rosto_fixo` | `true` para usar o `rosto` escrito e ignorar o automático (duas pessoas em cena, por exemplo) |
| `bloco` | nome do bloco; aparece nas mensagens e serve para o `cadencia_por_bloco` |
| `zoom_max` | teto do rosto fechado. Sem ele, o programa calcula pela resolução da gravação |
| `palavras` | caminho da transcrição, se não estiver ao lado do vídeo |
| `manter_pausas` | `true` para não tirar pausa nenhuma (cena com silêncio proposital) |

Gravação deitada vira vertical recortando em volta do `rosto`. Fala saiu corrida ou comida: `decupar --pausa 0.18 --pausa-frase 0.28`.

## plano.json

```json
{
 "paleta": "paleta.json",
 "base": "vsl-base.mp4",
 "saida": "vsl-editada.mp4",
 "cadencia": 2.3,
 "cadencia_por_bloco": {"oferta": 3.0},
 "som": true,
 "correcoes": {"palavra errada": "palavra certa"},
 "destaques": [
  {"quando": "eu sou fisioterapeuta", "pequena": "eu sou", "grande": "fisioterapeuta", "cor": "forte", "pos": "topo"},
  {"quando": "não precisa", "perto_de": "2:10", "grande": "não", "pequena": "precisa", "pequena_pos": "baixo", "cor": "negativo", "x": true}
 ],
 "apoio": [
  {"quando": "a calça não fecha", "dur": 2.5, "arquivo": "apoio/calca.mp4", "ini": 3, "foco": [0.5, 0.4]},
  {"quando": "olhava no espelho", "ate": "e chorava", "arquivo": "apoio/espelho.jpg"}
 ],
 "telas": [
  {"quando": "olha essa mensagem", "dur": 4.5, "tipo": "prova", "arquivo": "provas/aluna1.png", "sublinhar": [[0.05, 0.42, 0.90]], "seta": [0.90, 0.38]},
  {"quando": "o primeiro pilar", "dur": 2.5, "tipo": "pilar", "pequena": "pilar 1", "grande": "ativação", "arquivo": "apoio/icone.png"},
  {"quando": "alunas no mundo", "dur": 2.5, "tipo": "contador", "ate_numero": 1200, "prefixo": "+", "pequena": "alunas"}
 ],
 "climas": [{"quando": "eu me escondia", "ate": "nas fotos", "tipo": "pb"}],
 "segurar": [{"quando": "olha aqui", "ate": "desse jeito"}]
}
```

### Quando o efeito entra e sai (vale para todas as listas)

- `quando`: as palavras **como estão no `.roteiro.md`** da base, com ou sem as `correcoes`. Acento, vírgula e maiúscula não importam.
  Use 2 a 4 palavras seguidas; a frase aparece mais de uma vez, acrescente `perto_de` com o tempo aproximado.
- Saída: `ate` (a fala em que termina) ou `dur` (segundos). Sem nenhum dos dois, sai logo depois da fala: 0,45 s no destaque, 0,6 s na imagem, 0,8 s na tela.
- Só em último caso, `t` com o segundo exato no lugar de `quando`.

### Campos de cada lista

| Lista | Campos |
|---|---|
| `destaques` | `grande`; opcionais `pequena`, `pequena_pos` (`cima`/`baixo`), `cor` (`forte`, `negativo`, `positivo`, `alerta`, `branco`: o tom vem da `paleta`), `pos` (`baixo`, `topo`, `centro` ou altura em pixels), `tamanho` (padrão 190), `x`, `escurecer`, `livre` |
| `apoio` | `arquivo` (vídeo ou foto); `ini` = de onde começa o vídeo; `zoom` (1 ou mais) aproxima em volta do `foco` `[x, y]`, o ponto que não pode ser cortado. Aceita HEIC do iPhone. Sem som. Foto ganha aproximação lenta; `aproxima` (padrão 0.10) até 0.30 deixa o movimento de câmera evidente |
| `telas` | `prova`: `arquivo`, `sublinhar` com `[x inicial, y, x final]`, `seta` `[x, y]`, `grande`/`pequena` como título. `pilar`: `grande`, `pequena`, `arquivo`. `contador`: `ate_numero`, `de`, `prefixo`, `sufixo`, `pequena` |
| `climas` | `tipo`: `pb`, `escuro` (com `forca` de 0 a 1), `roxo`, `camera` |
| `segurar` | `nivel`: `medio` (padrão), `perto`, `fechado`, `muito-fechado`; `legenda_y` (ex.: 1600) desce a legenda só nesse trecho, quando a pessoa mostra algo na altura do peito |

Posições de `sublinhar` e `seta` vão de 0 a 1 dentro do print. Meça com `regua provas/aluna1.png` e confira num quadro.

`correcoes` troca palavra ou frase (`"cafesinho": "cafezinho"`); texto vazio apaga da legenda.

Gerais: `som: false` tira os efeitos sonoros; `trilha` (arquivo licenciado) e `trilha_db` (padrão -24) põem música, que
abaixa sozinha sob a voz; `legenda_y` fixa a altura da legenda em pixels.

## Rodar de novo

`montar` guarda os pedaços prontos em `.montagem-<plano>/`. `--de 60 --ate 90` renderiza só um trecho. `--paralelo 1` se
o computador estiver sendo usado. Terminada a VSL aprovada, a pasta `.montagem-*` e a `*-pedacos` podem ir para a lixeira.


## Depoimento animado

Quando o vídeo de apoio já traz a fala escrita (balão de mensagem com marca-texto acompanhando a leitura), use
`"sem_legenda": true` no item de `apoio`: a legenda some nesse trecho, para a pessoa ler um texto só.


## Animações prontas (viram MP4 e entram em `apoio`)

Rodam com `python3 scripts/<nome>.py`; o topo de cada arquivo traz os parâmetros. As cores saem da paleta do cliente.

| Script | Para quê |
|---|---|
| `anima-balao.py` | print real de aluna com marca-texto no ritmo da fala (use `sem_legenda`) |
| `anima-lista.py` | cartões que entram um a um: partes do programa, comparação de preço, passos da compra, três caminhos, botão com seta |
| `anima-celular.py` | aula real tocando num celular, quando a fala é "aulas gravadas" ou "comigo na tela" |
| `anima-oferta.py` | preço, selo de garantia e cartão final, com os textos no `config.json` |

Animação do mecanismo do produto é do cliente: procure em `<cliente>/edicao-de-video/animacoes/`.

Outros utilitários: `pexels.sh` (baixa vídeos e monta a folha de quadros) e `juntar.py` (vídeo completo).

Com 4 cartões use `y: 575, passo: 172`, senão o último encosta na legenda. Os tempos são os da base: decupou de novo, gere de novo.
Vídeo de banco: olhe o quadro em tamanho real antes de usar (já passou objeto errado na mão da modelo).
