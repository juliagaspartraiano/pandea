# PANDEA

Um sistema em Python que mede **eficiência produtiva** pelo modelo DDF
(*Directional Distance Function*, ou Função Distância Direcional), da família DEA
(*Data Envelopment Analysis*).

## O que ele responde, em uma frase

Dado um conjunto de unidades comparáveis — navios, fábricas, portos, fazendas — que
consomem recursos e entregam resultados, o sistema diz **quais estão operando no melhor
padrão possível e, para as demais, o quanto poderiam melhorar**.

O diferencial do DDF em relação ao DEA clássico é que ele lida bem com **resultados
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
| **β (beta)** | O quanto a unidade pode melhorar. **β = 0 significa eficiente**; quanto maior o β, mais longe da fronteira. |

Um β de 0,25 quer dizer, grosso modo, que aquela unidade poderia melhorar cerca de
**25%** na direção avaliada — produzindo mais e poluindo menos ao mesmo tempo.

## O que você precisa

1. **Python 3.10 ou mais novo** instalado. (Testado no 3.14.)
2. **Uma planilha** `.xlsx`, `.xls` ou `.csv` em que:
   - cada **linha** é uma unidade a avaliar;
   - cada **coluna** é uma variável;
   - existe uma coluna que **identifica** cada unidade (nome ou código).

## Instalação

Abra o terminal na pasta do projeto e rode, uma vez:

```
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
```

O primeiro comando cria um "ambiente isolado" — uma caixinha só deste projeto, para que
as ferramentas instaladas aqui não conflitem com outros programas da sua máquina. O
segundo entra nessa caixinha (você vai ver `(.venv)` aparecer no início da linha). O
terceiro instala as ferramentas, lendo a lista do arquivo `requirements.txt`.

Nas vezes seguintes, basta o `activate`.

## Como usar

Há dois caminhos: a **tela de navegador**, que está sendo construída e ainda não calcula,
e os **notebooks**, que são o jeito completo hoje.

### Pela tela (em construção)

```
.venv\Scripts\activate
streamlit run streamlit_app.py
```

O navegador abre sozinho. Para fechar, Ctrl+C no terminal.

O que a tela já faz:

- carregar a planilha (CSV ou Excel), por upload ou pelo exemplo pronto;
- mostrar a tabela como foi lida, e permitir ajustar a leitura (pular linhas do topo,
  escolher a aba) depois de você ver o arquivo, e não antes;
- deixar você dizer o que é cada coluna: identificador da DMU, input, output desejável,
  output indesejável ou coluna ignorada;
- conferir se isso forma um problema de DEA e dizer, em português, o que ainda falta.

**A tela ainda não calcula.** Quando a configuração está completa ela diz "Pronto para
calcular", mas o botão continua desligado: ligar o cálculo é o passo seguinte. Quem quer
resultado hoje usa os notebooks.

### Pelos notebooks

É o jeito completo, na pasta `notebooks/`:

| Notebook | Para quê |
|---|---|
| `00_analise_completa.ipynb` | Tudo em um só, com uma única célula de configuração no topo. **Comece por aqui.** |
| `01_entrada_dados.ipynb` | Versão didática, parte 1: só ler e conferir os dados. |
| `02_analise_resultados.ipynb` | Versão didática, parte 2: calcular, ver os gráficos e salvar. |

Para abrir:

```
.venv\Scripts\activate
jupyter lab
```

Em qualquer notebook, você edita **apenas as células marcadas com `>>> EDITE AQUI <<<`**:
o caminho da sua planilha e quais colunas são input, output desejável e output
indesejável. O resto roda sozinho.

Os três já vêm apontando para `data/DMUs_Inputs_Outputs.xlsx` e rodam sem você
mudar nada. Para usar outra planilha, é nessa célula que se mexe.

## O que sai no final

- Uma **tabela** com o β de cada unidade e se ela é eficiente ou não.
- Um **gráfico de barras** ordenado, da unidade mais ineficiente para a menos — verde para
  eficiente, laranja para ineficiente.
- Um **gráfico da fronteira**, mostrando as unidades em duas variáveis à sua escolha.
  Ele traz um aviso na tela porque mostra só 2 dimensões: uma unidade pode parecer longe
  da fronteira no gráfico e ainda assim ser eficiente por causa das outras variáveis.
- Uma **planilha de resultados** salva em `outputs/`, juntando seus dados originais com
  os β calculados.

## Estrutura do projeto

```
pandea/
├── src/pandea/          # a biblioteca — o "motor" de cálculo
│   ├── contrato.py      # o que o cálculo recebe e o que devolve
│   ├── io.py            # ler planilhas e salvar resultados
│   ├── utils.py         # conferir e organizar as colunas
│   ├── core.py          # o cálculo do DDF em si
│   └── viz.py           # os gráficos
├── app/                 # a tela de navegador
│   ├── principal.py     # monta a página
│   ├── carregar.py      # subir a planilha e mostrar o que foi lido
│   ├── classificar.py   # dizer o que é cada coluna
│   └── conferir.py      # ver se forma um problema de DEA
├── streamlit_app.py     # a porta de entrada da tela
├── .streamlit/          # configuração e cores da tela
├── notebooks/           # onde você trabalha
├── data/                # as planilhas de entrada
├── outputs/             # os resultados gerados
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
| `calcular_ddf(dados, retornos="VRS")` | Calcula o β de cada unidade. `"VRS"` ou `"CRS"`. |
| `plotar_betas(resultado, piores_n=None)` | Gráfico de barras do β. `piores_n` foca nas N piores. |
| `plotar_fronteira(dados, resultado, eixo_x, eixo_y)` | Gráfico da fronteira em 2 variáveis. |
| `salvar_resultados(resultado, caminho, dados=None)` | Salva em Excel ou CSV; cria a pasta se precisar. |

## Detalhes do modelo

- **Orientação C**: melhora os outputs desejáveis e os indesejáveis ao mesmo tempo.
- **Retornos de escala configuráveis**: `VRS` (padrão) ou `CRS`. O CRS é mais exigente e
  costuma apontar menos unidades como eficientes.
- **Valores negativos** são tratados por **translação de eixos** (soma-se uma constante à
  variável inteira). Isso força o modelo a VRS e tira aquela variável da direção de
  melhoria — o sistema avisa quando acontece.
- **Zeros** são aceitos normalmente.
- O solver usado é o **PuLP**, escolhido por deixar o código parecido com as fórmulas do
  modelo, o que facilita conferir se a implementação bate com a teoria.

## Referência

Picazo-Tadeo, A. J.; Beltrán-Esteve, M.; Gómez-Limón, J. A. (2012).
*Assessing eco-efficiency with directional distance functions.*
European Journal of Operational Research, 220(3), 798–809.

---

Projeto de trabalho de disciplina em Engenharia de Produção. O `CLAUDE.md` guarda o
registro completo das decisões de modelagem e do que ainda está em aberto.
