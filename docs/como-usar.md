# Como usar

Este roteiro usa a base de exemplo que já está no site. Na primeira vez, siga os passos com
o exemplo. Depois, repita com a sua planilha.

O formato da planilha, o que é cada tipo de coluna e como ler o índice estão no
**Manual de uso**, no fim da página **Início**. Os artigos de onde vem cada modelo estão
em **Referências**.

## 1. Abrir os dados

Na página **Início**, há dois botões:

| Botão | O que faz |
|---|---|
| Abrir exemplo pronto | abre a base de exemplo, que já está no site |
| Carregar minha planilha | leva à área de envio, para usar os seus dados |

Na primeira vez, use o exemplo. Os passos 2 a 5 abaixo usam ele.

<!-- CAPTURA 0: a página Início, com os botões "Abrir exemplo pronto" e "Carregar minha planilha" -->

### Com o exemplo

Clique em **Abrir exemplo pronto**. O site vai para a página **Dados e modelo** e mostra o
começo da planilha lida. A base tem 23 linhas, uma por navio em cada ano, e sete colunas.

Se você já estiver na página **Dados e modelo**, o botão **Usar o exemplo pronto** faz o
mesmo.

<!-- CAPTURA 1: a planilha do exemplo lida na página Dados e modelo -->

### Com a sua planilha

Clique em **Carregar minha planilha** e arraste o seu arquivo para a área de envio. O site
lê CSV e Excel. Se você já estiver na página **Dados e modelo** com outra planilha aberta,
clique antes em **Usar outra planilha**.

A planilha precisa ter uma linha por unidade e uma coluna por variável, com o nome de cada
coluna na primeira linha. Precisa também de uma coluna com um nome diferente para cada
unidade, e de pelo menos três variáveis: um input, um output desejável e mais uma.

<!-- CAPTURA 2: a área de envio da planilha -->

Se o site não ler a planilha como deveria:

| O que aparece | O que fazer |
|---|---|
| Uma mensagem em vermelho | ela diz qual linha ou coluna causou o problema e o que fazer |
| O cabeçalho errado, porque a planilha tem linhas de título no topo | abra **Ajustar leitura** e diga quantas linhas pular |
| Os dados de outra aba do arquivo | abra **Ajustar leitura** e escolha a aba |
| Um modelo marcado como **Bloqueado** | a planilha tem valor negativo; a explicação está abaixo dos cartões dos modelos |

## 2. Dizer o que é cada coluna

Em **O que é cada coluna**, cada coluna da planilha tem uma lista ao lado. Escolha na lista
o papel dela. No exemplo:

| Coluna | Papel |
|---|---|
| DMU | Identificador da DMU |
| Navio | Ignorada |
| Ano | Ignorada |
| Custos operacionais ($) | Input |
| Tempo de parada (dias) | Input |
| Quantidade de barris produzidos | Output desejável |
| Quantidade de gás queimado (mmscf) | Output indesejável |

Toda coluna começa como **Ignorada**, menos a que o site reconhece como identificador. No
exemplo, ele já marca a DMU; confira se acertou. Navio e Ano ficam como **Ignorada** porque a
coluna DMU já dá um nome diferente a cada linha.

Enquanto faltar alguma coisa, como o identificador, a página diz o que falta logo abaixo.

<!-- CAPTURA 3: as sete colunas com o papel escolhido -->

## 3. Escolher o modelo

Em **Modelo**, os três modelos aparecem lado a lado: DDF, BCC e CCR. A DDF já vem escolhida.
Para trocar, clique em **Escolher** embaixo do cartão do modelo.

Abaixo dos cartões há três campos:

| Campo | O que escolher |
|---|---|
| Tipo de retorno | VRS (retornos variáveis de escala) ou CRS (retornos constantes de escala) |
| Orientação | no BCC e no CCR, inputs ou outputs; na DDF, as variáveis que devem melhorar |
| Output indesejável | no BCC e no CCR, como tratar a coluna de gás; na DDF, fica desligado |

Para a primeira vez, deixe a DDF com o que já vem marcado: VRS, e a orientação com os dois
outputs, barris e gás.

No BCC e no CCR, o campo **Output indesejável** começa vazio, com "Escolha um tratamento".
As duas opções são **Como input** e **Inverso 1/b**. Logo abaixo aparece o que pesa contra
cada uma. O cálculo só sai depois de escolher.

<!-- CAPTURA 4: os cartões dos modelos e os três campos -->

## 4. Calcular e ler o resultado

Em **Calcular**, clique em **Calcular**. Se o botão estiver cinza, ainda falta resolver
alguma coisa nos passos 2 ou 3, e a página diz o quê, acima do botão.

O cálculo leva alguns segundos, e o site vai sozinho para a página **Resultados**. Nela:

| Parte da página | O que mostra |
|---|---|
| Resumo | o modelo usado, quantas unidades estão na fronteira e como ler o índice deste modelo |
| Distância até a fronteira | um gráfico com o índice de cada unidade |
| Índices de eficiência | o índice de cada unidade e se ela é eficiente |
| Quanto ainda dá para melhorar pelas folgas | o que ainda pode ser reduzido ou aumentado em cada variável |
| Uma DMU de cada vez | escolha uma unidade na lista para ver os alvos e com quem ela é comparada (benchmarks) |

Com o exemplo e a DDF em VRS, 8 unidades ficam na fronteira: A, D, E, I, R, S, T e W.

<!-- CAPTURA 5: a página Resultados, com o Resumo e a tabela de índices -->

## 5. Baixar o resultado

No fim da página **Resultados**, em **Exportar**:

| Botão | O que sai |
|---|---|
| Baixar Excel | cinco abas: a configuração usada, os índices, as folgas, os alvos e os benchmarks |
| Baixar CSV | só os índices; para abrir no Excel, use o botão Baixar Excel |
| Montar o relatório | leva à página **Relatório**, onde sai o PDF |

Na página **Relatório**:

1. Escolha para quem é o relatório: **Quem conhece DEA** ou **Quem não conhece DEA**.
2. Se quiser, escreva um título e o que são os dados, em **Sobre os dados**.
3. Marque o que entra no relatório.
4. Em **Sua leitura dos resultados**, escreva o que os números querem dizer. O botão
   **Sugerir um rascunho** monta um texto a partir dos números, para você revisar.
5. Clique em **Baixar PDF**.

<!-- CAPTURA 6: a página Relatório, com o botão Baixar PDF -->

Para dúvidas ou sugestões, use o link de e-mail na barra lateral.
