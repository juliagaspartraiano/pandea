# sistema-ddf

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
| **Insumo** | O que a unidade consome (custo, horas, energia). Quanto menos, melhor. |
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
pip install pandas pulp plotly openpyxl jupyter
```

O primeiro comando cria um "ambiente isolado" — uma caixinha só deste projeto, para que
as ferramentas instaladas aqui não conflitem com outros programas da sua máquina. O
segundo entra nessa caixinha (você vai ver `(.venv)` aparecer no início da linha). O
terceiro instala as ferramentas.

Nas vezes seguintes, basta o `activate`.

## Como usar

O jeito recomendado é pelos notebooks, na pasta `notebooks/`:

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
o caminho da sua planilha e quais colunas são insumo, output desejável e output
indesejável. O resto roda sozinho.

> ⚠️ **Os notebooks ainda apontam para uma planilha antiga** (`Dados_DDF_primeiro_teste.xlsx`),
> que não está mais no repositório, e trazem a configuração de colunas dela. Antes de rodar,
> troque o caminho e os nomes das colunas na célula de configuração pelos da planilha que
> você for usar. Corrigir isso é uma pendência aberta (Seção 24 do `CLAUDE.md`).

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
sistema-ddf/
├── src/ddf/          # a biblioteca — o "motor" de cálculo
│   ├── io.py         # ler planilhas e salvar resultados
│   ├── utils.py      # conferir e organizar as colunas
│   ├── core.py       # o cálculo do DDF em si
│   └── viz.py        # os gráficos
├── notebooks/        # onde você trabalha
├── data/             # as planilhas de entrada
├── outputs/          # os resultados gerados
└── CLAUDE.md         # histórico de decisões do projeto
```

A separação é proposital: **o motor de cálculo não sabe que existem notebooks**. Isso
permite trocar a interface no futuro (por um app web, por exemplo) sem mexer em nenhuma
fórmula.

## As funções da biblioteca

| Função | O que faz |
|---|---|
| `ler_dados(caminho, linhas_a_pular=0, aba=0)` | Lê CSV ou Excel, detectando sozinho o formato. |
| `limpar_nomes_colunas(tabela)` | Remove espaços invisíveis dos nomes das colunas — problema comum ao copiar do Excel. |
| `classificar_variaveis(tabela, coluna_id, insumos, outputs_bons, outputs_indesejaveis)` | Confere e organiza as colunas por papel. Avisa em português se algo estiver errado. |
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
