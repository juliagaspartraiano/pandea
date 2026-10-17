# PANDEA

Um sistema em Python que mede **eficiência produtiva** pelos modelos da família DEA
(*Data Envelopment Analysis*). Calcula três: a **DDF** (*Directional Distance
Function*, ou Função Distância Direcional), o **BCC** (Banker, Charnes e Cooper) e o
**CCR** (Charnes, Cooper e Rhodes).

## O que ele responde, em uma frase

Dado um conjunto de unidades comparáveis — navios, fábricas, portos, fazendas — que
consomem recursos e entregam resultados, o sistema diz **quais estão operando no melhor
padrão possível e, para as demais, o quanto poderiam melhorar**.

O diferencial da DDF em relação ao DEA clássico é que ela lida bem com **resultados
indesejáveis**: coisas que a unidade produz mas gostaria de reduzir, como refugo,
emissões ou gás queimado. O modelo busca, ao mesmo tempo, *aumentar* o que é bom e
*reduzir* o que é ruim.

## Vocabulário mínimo

| Termo | O que significa aqui |
|---|---|
| **DMU** | Cada unidade avaliada (uma linha da sua planilha). |
| **Input** | O que a unidade consome (custo, horas, energia). Quanto menos, melhor. |
| **Output desejável** | O que a unidade entrega e se quer aumentar (produção, vendas). |
| **Output indesejável** | O que ela também produz mas se quer reduzir (emissões, refugo). |
| **Fronteira** | A "régua" formada pelas melhores unidades do conjunto. |
| **β (beta)** | O índice de eficiência da DDF: o quanto a unidade pode melhorar. **β = 0 significa eficiente**; quanto maior o β, mais longe da fronteira. |
| **Índice radial** | O índice de eficiência do BCC (e, depois, do CCR). Vai de 0 a 1, e **1 significa eficiente**; quanto menor, mais longe da fronteira. |
| **Orientação** | No BCC, o lado que a unidade ajusta para chegar à fronteira: **a outputs** (produzir mais com o que tem) ou **a inputs** (gastar menos para produzir o mesmo). |

Um β de 0,25 quer dizer, grosso modo, que aquela unidade poderia melhorar cerca de
**25%** na direção avaliada, produzindo mais e poluindo menos ao mesmo tempo. Um índice
radial de 0,80 orientado a outputs quer dizer que ela poderia produzir 1/0,80 = 1,25
vezes o que produz, ou 25% a mais, com os mesmos inputs.

**As duas escalas correm em sentidos opostos**, e é por isso que a tela diz, ao lado de
todo número, de que modelo ele veio.

## O que você precisa

1. **Python 3.10 ou mais novo** instalado. (Testado no 3.14.)
2. **Uma planilha** `.xlsx`, `.xls` ou `.csv` em que:
   - cada **linha** é uma unidade a avaliar;
   - cada **coluna** é uma variável;
   - existe uma coluna que **identifica** cada unidade (nome ou código).

## Instalação

O ambiente é montado pelo [uv](https://docs.astral.sh/uv/), um programa que cria o
ambiente isolado do projeto e instala nele as ferramentas. Instale o uv uma vez na
máquina, seguindo a página dele, e depois abra o terminal na pasta do projeto e rode:

```
uv sync --group trabalho
```

Esse comando cria um "ambiente isolado", a pasta `.venv`, só deste projeto, para que as
ferramentas instaladas aqui não conflitem com outros programas da sua máquina. Em seguida
instala nela as versões exatas que estão no arquivo `uv.lock`, que são as mesmas que o
servidor da tela usa. Se faltar o Python certo, o uv baixa sozinho.

O `--group trabalho` acrescenta as ferramentas de trabalho, o Jupyter e o pytest, que
servem para os **notebooks** e para a **conferência automática**. O servidor que publica a
tela não as instala, porque não tem uso para elas. Sem o `--group trabalho`, o `uv sync`
tira essas duas do ambiente.

Nas vezes seguintes não é preciso rodar nada antes: cada comando abaixo começa com
`uv run`, que usa o ambiente do projeto sem precisar ativá-lo. Rode o `uv sync --group
trabalho` de novo só quando o `uv.lock` mudar.

## Como usar

Há dois caminhos, e os dois calculam a mesma coisa, pelo mesmo motor: a **tela de
navegador**, que não exige saber programar, e os **notebooks**, que mostram o caminho
passo a passo.

### Pela tela

```
uv run streamlit run streamlit_app.py
```

O navegador abre sozinho. Para fechar, Ctrl+C no terminal.

São quatro páginas, na ordem em que se usa:

**Início** apresenta a ferramenta e diz contra o que cada modelo foi conferido.

**Dados e modelo** é onde o problema é definido:

- carregar a planilha (CSV ou Excel), por upload ou pelo exemplo pronto;
- mostrar a tabela como foi lida, e permitir ajustar a leitura (pular linhas do topo,
  escolher a aba) depois de você ver o arquivo, e não antes;
- dizer o que é cada coluna: identificador da DMU, input, output desejável, output
  indesejável ou coluna ignorada. São necessárias pelo menos três variáveis;
- escolher o modelo e o tipo de retorno. Os três calculam: DDF, BCC e CCR. Um modelo que
  a sua tabela não admite aparece bloqueado, com o motivo escrito e a indicação de qual
  usar no lugar;
- escolher a **orientação do BCC e do CCR**, a inputs ou a outputs. O BCC existe só com
  retornos variáveis (VRS) e o CCR só com retornos constantes (CRS), e a tela já os
  oferece assim. No CCR o índice é o mesmo nas duas orientações, e os alvos mudam;
- no BCC e no CCR com coluna de output indesejável, **escolher o tratamento** no campo
  "Output indesejável": a coluna como input, ou o inverso 1/b como output desejável.
  Nenhum vem marcado, e a tela mostra os problemas de cada um ao lado, e lembra que a DDF
  é a formulação adequada para esse dado. O inverso não aceita zero nem valor negativo na
  coluna;
- escolher **a que variáveis o modelo é orientado**, quando ele for a DDF. Pode ser
  qualquer combinação, de qualquer papel: todos os outputs (que é como a tela começa e
  como a conferência dos 23 navios foi feita), só um output, um input e um output. Uma
  variável com valor negativo não aparece na lista, porque ela é transladada e variável
  transladada não recebe melhoria;
- conferir se isso forma um problema de DEA e dizer, em português, o que ainda falta.
  Quando não falta nada, o botão **Calcular** liga.

**Resultados** mostra o que saiu:

- o resumo: quantas unidades, quantas na fronteira, a média do índice das demais (o β na
  DDF, a eficiência no BCC), e a frase que diz como ler o número deste modelo;
- o gráfico da distância de cada unidade até a fronteira. No BCC o eixo não começa no
  zero, porque o índice se amontoa perto de 1 e a barra desde o zero esconderia as
  diferenças;
- a tabela dos índices de eficiência, da melhor para a pior;
- o detalhe de uma DMU por vez, com os alvos nas variáveis que o índice move, as folgas
  e as unidades de referência com o λ de cada uma;
- os botões para baixar o resultado.

**Relatório** ainda é esboço, e diz o que vai conter.

Duas regras atravessam a tela. **Número nenhum aparece sem dizer de onde veio**, porque o
índice não significa a mesma coisa nos três modelos: na DDF o zero é eficiente, nos
radiais é o 1. E **enquanto não houver cálculo, a página de resultados fica vazia**, sem
número de exemplo, para que valor ilustrativo não acabe saindo daqui num print como se
fosse resultado.

### Pelos notebooks

Mesmo motor, na pasta `notebooks/`. Serve para acompanhar o cálculo por dentro e para
usar o resultado dentro de outra análise:

| Notebook | Para quê |
|---|---|
| `00_analise_completa.ipynb` | Tudo em um só, com uma única célula de configuração no topo. **Comece por aqui.** |
| `01_entrada_dados.ipynb` | Versão didática, parte 1: só ler e conferir os dados. |
| `02_analise_resultados.ipynb` | Versão didática, parte 2: calcular, ver os gráficos e salvar. |

Para abrir:

```
uv run jupyter lab
```

Em qualquer notebook, você edita **apenas as células marcadas com `>>> EDITE AQUI <<<`**:
o caminho da sua planilha e quais colunas são input, output desejável e output
indesejável. O resto roda sozinho.

Os três já vêm apontando para `data/DMUs_Inputs_Outputs.xlsx` e rodam sem você
mudar nada. Para usar outra planilha, é nessa célula que se mexe.

## O que sai no final

- Uma **tabela** com o β de cada unidade e se ela é eficiente ou não.
- Um **gráfico de barras** ordenado, da unidade mais ineficiente para a menos — verde para
  eficiente, amarelo para fracamente eficiente e vermelho para ineficiente, com a legenda
  em cima.
- Um **gráfico da fronteira**, mostrando as unidades em duas variáveis à sua escolha.
  Ele traz um aviso na tela porque mostra só 2 dimensões: uma unidade pode parecer longe
  da fronteira no gráfico e ainda assim ser eficiente por causa das outras variáveis.
- Uma **planilha de resultados** salva em `outputs/`, juntando seus dados originais com
  os β calculados.

Pela tela, o download traz o mesmo conteúdo em dois formatos:

- **Excel**, com cinco abas: a configuração que gerou os números, os índices de
  eficiência, as folgas, os alvos e os benchmarks. A aba da configuração existe para que
  o arquivo diga sozinho de onde veio, meses depois;
- **CSV**, só com os índices, porque CSV não tem abas.

O nome do arquivo traz o modelo e o tipo de retorno, para que dois downloads da mesma
tarde não fiquem indistinguíveis na pasta.

## A conferência automática

Um comando responde se o motor continua devolvendo os mesmos números de sempre:

```
uv run pytest
```

São 56 conferências, e levam cerca de dois minutos, porque o BCC resolve quatro bases
nas duas orientações.

| O que confere | Contra o quê | O que prova |
|---|---|---|
| DDF: os 23 índices, em CRS e em VRS, pelas duas portas do cálculo | `gabaritos/`, rodada de 24/08 | que o motor não mudou |
| DDF: folgas, alvos e benchmarks | `instantaneos/`, rodada de 16/09 | que o motor não mudou |
| DDF: os 23 índices, as 8 eficientes e as referências, em VRS | o Projeto Final de onde a base saiu | **que o número está certo** |
| DDF: a orientação escolhida e as regras dos valores negativos | as instruções da orientadora de 21/09 | que as regras valem |
| BCC a outputs: 171 índices, os eficientes, as referências, os λ e os alvos | quatro trabalhos publicados, calculados no SIAD | **que o número está certo** |
| BCC a inputs: eficientes, escala do índice e alvos das eficientes | três propriedades da teoria | que o cálculo se comporta como deve |

**A exigência é diferença zero nas conferências contra o próprio motor**, porque os
arquivos guardados têm todas as casas decimais, e ali qualquer diferença é mudança de
comportamento. **Contra fonte publicada é de arredondamento**, porque as fontes publicam
duas casas.

**O BCC orientado a inputs não tem número publicado para comparar**: nenhum dos quatro
trabalhos rodou essa orientação. O que está conferido, e o que não está, fica escrito em
`gabaritos/README.md`.

Quando falha, a mensagem diz qual unidade divergiu, o valor guardado, o valor novo e a
diferença entre os dois.

Rode antes e depois de mexer no cálculo. É o que permite reorganizar o motor sem ficar
conferindo número a número na mão.

## Estrutura do projeto

```
pandea/
├── src/pandea/          # a biblioteca — o "motor" de cálculo
│   ├── contrato.py      # o que o cálculo recebe e o que devolve
│   ├── io.py            # ler planilhas e salvar resultados
│   ├── utils.py         # conferir e organizar as colunas
│   ├── core.py          # o caminho comum aos modelos, e a porta única
│   ├── ddf.py           # o cálculo da DDF
│   ├── radial.py        # o cálculo do BCC e do CCR, nas duas orientações
│   └── viz.py           # os gráficos
├── app/                 # a tela de navegador
│   ├── principal.py     # monta a navegação e as quatro páginas
│   ├── inicio.py        # página 1: o que a ferramenta faz
│   ├── dados.py         # página 2: encadeia as quatro etapas abaixo
│   ├── carregar.py      #   subir a planilha e mostrar o que foi lido
│   ├── classificar.py   #   dizer o que é cada coluna
│   ├── conferir.py      #   ver se forma um problema de DEA, e escolher o modelo
│   ├── calculo.py       #   o botão que roda, e o resultado que fica guardado
│   ├── resultados.py    # página 3: o que saiu do cálculo
│   ├── relatorio.py     # página 4: esboço
│   ├── estilo.py        # as peças visuais repetidas
│   └── navegacao.py     # como uma página leva para outra
├── streamlit_app.py     # a porta de entrada da tela
├── .streamlit/          # configuração e cores da tela
├── notebooks/           # onde você trabalha
├── data/                # as planilhas de entrada
├── gabaritos/           # resultados conferidos contra trabalho publicado
├── instantaneos/        # folgas, alvos e benchmarks, para acusar mudança
├── tests/               # a conferência automática
├── conftest.py          # diz aos testes onde a biblioteca mora
├── outputs/             # os resultados gerados
├── docs/design.md       # as regras visuais da tela
├── docs/modelo-novo.md  # como um modelo novo entra no motor
└── CLAUDE.md            # histórico de decisões do projeto
```

A separação é proposital: **o motor de cálculo não sabe que existem notebooks nem que
existe uma tela**. Nenhum arquivo de `src/pandea/` importa nada de `app/`. É o que permite
trocar a interface sem mexer em nenhuma fórmula, e o que mantém os notebooks funcionando
sem depender do Streamlit.

## O contrato

`contrato.py` define, num lugar só, o formato da conversa entre a interface e o cálculo:

> qualquer que seja o modelo, o cálculo **recebe sempre a mesma coisa** (a tabela de DMUs
> mais a configuração escolhida) e **devolve sempre a mesma coisa**
> (índice de eficiência, folgas, benchmarks e alvos).

É essa regra que faz um modelo novo não obrigar a mexer na tela. `ConfiguracaoDEA` é o
lado de entrada, e recusa combinações que não existem em teoria: BCC só com retornos
variáveis, CCR só com constantes, e modelo radial com output indesejável só depois de
escolhido o tratamento. `ResultadoDEA` é o lado de saída.

Uma armadilha que vale conhecer: o índice de eficiência não significa a mesma
coisa nos três modelos. Na DDF é o β, e **zero** quer dizer eficiente; nos
modelos radiais o índice vai até 1, e é **1** que quer dizer eficiente. Por
isso o resultado traz também a coluna `eficiente`, que vale igual para os
três.

## As funções da biblioteca

| Função | O que faz |
|---|---|
| `ler_dados(origem, linhas_a_pular=0, aba=0)` | Lê CSV ou Excel, detectando sozinho o formato. A `origem` pode ser o caminho de um arquivo no disco (como nos notebooks) ou um arquivo já em memória (como o que a tela entrega quando o usuário sobe a planilha). |
| `listar_abas(origem)` | Diz quais abas um Excel tem, sem ler os dados. Lista vazia para CSV, que não tem abas. |
| `limpar_nomes_colunas(tabela)` | Remove espaços invisíveis dos nomes das colunas — problema comum ao copiar do Excel. |
| `classificar_variaveis(tabela, coluna_id, inputs, outputs_bons, outputs_indesejaveis)` | Confere e organiza as colunas por papel. Avisa em português se algo estiver errado. Os avisos são impressos e também ficam guardados em `.avisos`, para que uma tela consiga mostrá-los. |
| `calcular(tabela, config)` | A porta única do cálculo, para qualquer modelo. Recebe a tabela e uma `ConfiguracaoDEA`, e devolve um `ResultadoDEA` com índices, folgas, benchmarks e alvos. É por onde a tela calcula. |
| `calcular_ddf(dados, retornos="VRS")` | Calcula o β de cada unidade. `"VRS"` ou `"CRS"`. É a porta antiga dos notebooks, só da DDF. |
| `plotar_betas(resultado, piores_n=None)` | Gráfico de barras do β da DDF. `piores_n` foca nas N piores. |
| `plotar_indices_radiais(resultado)` | Gráfico de barras do índice do BCC, com o eixo cortado perto de 1. |
| `plotar_fronteira(dados, resultado, eixo_x, eixo_y)` | Gráfico da fronteira em 2 variáveis. |
| `salvar_resultados(resultado, caminho, dados=None)` | Salva em Excel ou CSV; cria a pasta se precisar. |

## Detalhes dos modelos

### DDF

- **Orientação escolhida por variável**: a DDF melhora as variáveis que você marcar, em
  qualquer combinação de inputs e outputs. A direção padrão é a **orientação C**, que
  melhora os outputs desejáveis e os indesejáveis ao mesmo tempo, e é a que o gabarito dos
  23 navios guarda.
- **Retornos de escala configuráveis**: `VRS` (padrão) ou `CRS`. O CRS é mais exigente e
  costuma apontar menos unidades como eficientes.
- **Valores negativos** são tratados por **translação de eixos** (soma-se uma constante à
  variável inteira). Disso vêm três consequências, e o sistema avisa em todas: o cálculo
  passa a ser em VRS; a variável transladada não recebe melhoria, e por isso não pode ser
  orientada; e um modelo que só existe em CRS, como o CCR, fica bloqueado para aquela
  tabela, com a indicação de qual modelo usar no lugar.
- **Zeros** são aceitos normalmente.
### BCC

- **Só existe com retornos variáveis de escala (VRS)**: é a restrição de que os λ somam
  1, e é ela que distingue o BCC do CCR.
- **Duas orientações**: a outputs, o índice é 1/φ, na convenção do SIAD, em que φ é o
  quanto os outputs poderiam crescer; a inputs, o índice é θ, a fração dos inputs que
  bastaria. O índice muda com a orientação; o conjunto de unidades eficientes sem folga,
  não.
- **Duas fases**, como na DDF: a primeira acha o índice, a segunda escolhe, entre as
  misturas de referências que alcançam esse índice, a de maior folga. É da segunda que
  saem as folgas, os alvos e os λ.
- **Output indesejável** é aceito com um dos dois tratamentos, escolhido por quem calcula,
  como no CCR (abaixo).

### CCR

- **Só existe com retornos constantes de escala (CRS)**: é o BCC sem a restrição de que os
  λ somam 1. Os dois moram em `radial.py`.
- **Duas orientações**, e o índice é o mesmo nas duas; os alvos mudam.
- **Não aceita variável negativa**: a translação exige VRS. A recusa diz o motivo e indica
  outro modelo.

### Output indesejável no BCC e no CCR

Os modelos radiais não tratam output indesejável. Com uma coluna indesejável, é preciso
escolher o tratamento, e nenhum é padrão (decisão de 21/08/2026 com a Profa. Lidia):

- **"input"**: a coluna entra na conta junto com os inputs;
- **"inverso"**: a coluna vira média(b)/b e entra como output desejável. A constante não
  muda o índice e mantém a coluna perto de 1, onde o solver é preciso. Não aceita zero nem
  negativo.

Nos dois, folga e alvo da coluna voltam com o nome dela e na escala da planilha. A
conferência está em `tests/test_tratamento_indesejavel.py` e na `gabaritos/README.md`.

### Nos três

- O solver usado é o **PuLP**, escolhido por deixar o código parecido com as fórmulas do
  modelo, o que facilita conferir se a implementação bate com a teoria.

## Referências

Banker, R. D.; Charnes, A.; Cooper, W. W. (1984).
*Some models for estimating technical and scale inefficiencies in data envelopment
analysis.* Management Science, 30(9), 1078–1092.

Picazo-Tadeo, A. J.; Beltrán-Esteve, M.; Gómez-Limón, J. A. (2012).
*Assessing eco-efficiency with directional distance functions.*
European Journal of Operational Research, 220(3), 798–809.

---

Projeto de trabalho de disciplina em Engenharia de Produção. O `CLAUDE.md` guarda o
registro completo das decisões de modelagem e do que ainda está em aberto.
