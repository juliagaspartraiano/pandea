# Gabaritos

Resultados guardados de uma rodada que já foi conferida, usados para provar que uma mudança
no motor não alterou o número que ele devolve.

**A regra desta pasta: arquivo de gabarito não se regenera.** Se o motor mudar e o gabarito
for regravado junto, ele passa a concordar com o motor por construção, e deixa de servir
para alguma coisa. Quando um número aqui precisar mudar de verdade, entra arquivo novo, com
a data e o motivo, e o antigo fica.

## O que tem aqui

| Arquivo | Origem | Modelo | Tipo de retorno | DMUs | Eficientes |
|---|---|---|---|---|---|
| `ddf_navios_VRS.csv` | rodada do motor, 24/08 | DDF, orientação simultânea | VRS | 23 | 8 |
| `ddf_navios_CRS.csv` | rodada do motor, 24/08 | DDF, orientação simultânea | CRS | 23 | 6 |
| `ddf_navios_VRS_ferreira2024.csv` | **fonte publicada**, Tabela 19 | DDF 2, a mesma formulação | VRS | 23 | 8 |
| `ddf1_navios_VRS_ferreira2024.csv` | **fonte publicada**, Tabela 15 | DDF 1, direção só no gás | VRS | 23 | 8 |
| `bcc_varejo_VRS_saboia2020.csv` | **fonte publicada**, Saboia Junior (2020), Tabela 2 | BCC orientado a outputs | VRS | 45 | 12 |
| `bcc_varejo_grupo2_VRS_saboia2020.csv` | **fonte publicada**, Saboia Junior (2020), Tabela 4 | BCC orientado a outputs | VRS | 34 | 9 |
| `bcc_varejo_grupo2_alvos_saboia2020.csv` | **fonte publicada**, Saboia Junior (2020), Tabela 5 | alvos do anterior | VRS | 25 | |
| `bcc_ies_VRS_freitasalves2016.csv` | **fonte publicada**, Freitas Alves (2016), Tabela 9 e Anexo II | BCC orientado a outputs | VRS | 69 | 6 |
| `bcc_navios_VRS_ferreira2024.csv` | **fonte publicada**, Ferreira (2024), Tabela 11 | BCC orientado a outputs | VRS | 23 | 8 |
| `ccr_ies_CRS_freitasalves2016.csv` | **fonte publicada**, Freitas Alves (2016), Tabela 7 | CCR orientado a outputs | CRS | 69 | 3 |

Os quatro casos do BCC estão descritos na seção "Os gabaritos do BCC", e o do CCR na seção
"O gabarito do CCR", as duas no fim deste arquivo.

Os dois primeiros guardam β, com todas as casas. O terceiro guarda o que a fonte publica:
eficiência entre 0 e 1, com duas casas, e o conjunto de referências de cada unidade. As
colunas dele dizem de onde cada linha veio, porque um arquivo que não informa a origem não
serve de gabarito.

Colunas: `modelo`, `tipo_retorno`, `DMU`, `beta`, `situacao`. As duas primeiras se repetem em
toda linha de propósito, para que o arquivo diga sozinho o que ele é. Um gabarito que não
informa como foi produzido não serve de gabarito.

Gerados em 01/09/2026, a partir do commit `dead353`, no início da quinzena 2.

O `ddf_navios_VRS.csv` reproduz, com diferença zero, os betas de `outputs/resultados_ddf.xlsx`,
que é a rodada de 24/08 com que a quinzena 1 fechou. O CRS não existia guardado até agora.

As 6 unidades eficientes em CRS são um subconjunto das 8 em VRS, que é o que a teoria manda:
a fronteira de retornos constantes é mais exigente.

## Como foram produzidos

Pelo mesmo caminho do `notebooks/00_analise_completa.ipynb`, com a célula "EDITE AQUI"
como está hoje, mudando apenas o tipo de retorno entre as duas rodadas:

```python
tabela = limpar_nomes_colunas(ler_dados("data/DMUs_Inputs_Outputs.xlsx"))
dados = classificar_variaveis(
    tabela,
    coluna_id="DMU",
    inputs=["Custos operacionais ($)", "Tempo de parada (dias)"],
    outputs_bons=["Quantidade de barris produzidos"],
    outputs_indesejaveis=["Quantidade de gás queimado (mmscf)"],
)
resultado = calcular_ddf(dados, retornos="VRS")   # e depois "CRS"
```

O código de geração fica aqui escrito, e não como script pronto para rodar. Um script na
pasta convida a ser executado de novo depois de uma mudança no motor, que é exatamente o que
não pode acontecer.

## Para que servem

Na quinzena 2, à mão: a tela precisa devolver estes mesmos betas, em VRS e em CRS, com
diferença zero. Foi a conferência de fechamento do Marco 1.

**Desde 16/09/2026 eles rodam sozinhos.** São o primeiro caso da conferência automática, em
`tests/test_gabaritos_ddf.py`, que confere os 23 índices nos dois tipos de retorno e pelas
duas portas do cálculo. Um comando roda tudo:

```
.venv\Scripts\activate
pytest
```

A pasta `instantaneos/`, criada no mesmo dia, guarda folgas, alvos e benchmarks, e vale para
ela a mesma regra de não regenerar.

**Ressalva registrada em 16/09/2026:** os dois arquivos desta pasta guardam a rodada de
24/08 do próprio notebook, e não os números publicados. Sozinhos, eles provam que o motor não
mudou, e não que o número está certo.

## A conferência da DDF contra a fonte, 16/09/2026

A base de navios saiu do Projeto Final de **João Pedro de Sousa Soares Castanhola Ferreira**
(UFF, 2024, orientado pela Profa. Lidia Angulo Meza), e a Tabela 8 dele é exatamente o
`data/DMUs_Inputs_Outputs.xlsx`, com os dados já normalizados por variável. Ele aplica três
modelos, e o que chama de **DDF 2**, com direção de aumentar os barris e reduzir o gás
queimado, é a mesma formulação que o PANDEA calcula.

| O que foi conferido | Resultado |
|---|---|
| 23 índices, em VRS | batem nas duas casas publicadas, diferença zero |
| as 8 DMUs eficientes | o mesmo conjunto: A, D, E, I, R, S, T, W |
| 23 conjuntos de benchmarks | 22 idênticos |

**A conversão de escala é o que escondia a coincidência.** O trabalho publica eficiência
entre 0 e 1, e não o β. A relação é `eficiência = (1 - β) / (1 + β)`. Sem ela, as duas
tabelas parecem discordar em quase todas as linhas, e foi por isso que a conferência demorou
a acontecer.

A única diferença de benchmark é a DMU O: o motor lista E, T e W, e o trabalho lista E e W. O
λ de T vale 0,000046, valor que o SIAD corta e que o PANDEA mantém, porque a tolerância daqui
é 1e-6. É diferença de corte, e não de solução.

A conferência roda sozinha, em `tests/test_fonte_ddf_navios.py`, e lê o
`ddf_navios_VRS_ferreira2024.csv`. São três dos treze testes do projeto, e os únicos que
provam correção: os outros dez comparam o motor com ele mesmo.

**Com isso, os β guardados nos dois primeiros arquivos passam a valer também como correção**,
e não só como detecção de mudança: são os mesmos números que, convertidos, reproduzem a
fonte.

## A DDF 1 contra a fonte, 27/10/2026

O mesmo trabalho roda uma segunda DDF, que chama de **DDF 1**: direção de só reduzir o gás
queimado, com os barris e os inputs fixos (Tabela 15). No PANDEA é a DDF com
`variaveis_orientadas` igual à coluna do gás, que existe desde 21/09. Entrou na T1 da
quinzena 7, no mesmo `tests/test_fonte_ddf_navios.py`, que roda os dois casos.

| O que foi conferido | Resultado |
|---|---|
| 23 índices, em VRS | batem nas duas casas publicadas |
| as 8 DMUs eficientes | as mesmas da DDF 2: A, D, E, I, R, S, T, W |
| 23 conjuntos de benchmarks | 22 idênticos |

**A conversão é a mesma da DDF 2**, `(1 - β) / (1 + β)`: é a equação 16 do trabalho, que
cita Caiado et al. (2020), e vale ali para as duas DDF. **Não é a que a tela mostra para essa
direção.** A coluna de eficiência de 23/10 (`ddf.eficiencia_do_beta`) usa `1 - β` quando a
direção só reduz. O β é o mesmo, e a coluna diverge da fonte: na DMU B, 0,58 na tela e 0,41
no trabalho. Fica para a Profa. Lidia decidir qual conversão a tela usa.

**A diferença de benchmark é a DMU J**, e ela não é de corte. A tabela lista E e W; o motor
lista E, T e W, com λ de T igual a 0,506. Resolvendo a PL da J só com E e W, o melhor β é
0,068, que daria eficiência 0,87, e o trabalho publica 0,72, que é o β de 0,162 do motor. O
índice publicado só se alcança com T, então é a lista publicada que perdeu a T. O teste
trata a J como exceção nomeada, com o motivo escrito.

## Tolerância: dois critérios, e o motivo de serem dois

Os arquivos desta pasta exigem **diferença zero**, e isso vale enquanto eles vierem do
próprio motor, gravados de notebook, com todas as casas decimais. Aí qualquer diferença é
mudança de comportamento, e arredondamento não entra na conversa.

**Os gabaritos do BCC e do CCR, que chegam nas quinzenas 4 e 5, não vão poder exigir isso.**
Eles vêm de Projetos Finais publicados, cujas tabelas trazem porcentagem com duas casas. O
critério ali é outro: o número calculado, arredondado para duas casas, tem de dar o mesmo
número publicado. Exigir diferença zero contra uma fonte de duas casas é exigir o
impossível, e afrouxar a exigência dos arquivos daqui por causa disso seria jogar fora a
única coisa que eles provam.

Escrito aqui porque é aqui que alguém vai procurar a regra, meses depois, na hora de montar
a conferência dos outros dois modelos.

**De onde esses gabaritos saíram**, conferidos em 15/09/2026 no repositório de trabalho
(`JuliaOS`). Os do BCC entraram aqui em 24/09/2026, e o do CCR em 09/10/2026.

| Modelo | Fonte | Nota de leitura |
|---|---|---|
| BCC | Saboia Junior (UFF, 2020), 45 filiais de varejo | `areas/dea/gabarito-bcc-varejo.md` |
| CCR | Freitas Alves (UFF, 2016), 69 cursos de engenharia | `areas/dea/gabarito-ccr-ies.md` |

As duas notas transcrevem os dados e os resultados publicados, porque os PDFs ficam fora do
git. O caso do CCR traz também um BCC sobre os mesmos dados, o que dá, de quebra, como
conferir que o índice do BCC nunca fica abaixo do índice do CCR.

## Os gabaritos do BCC, 24/09/2026

Quatro casos, todos de Projetos Finais da UFF orientados pela Profa. Lidia e calculados no
SIAD. Entraram antes do código do BCC, pelo mesmo motivo da DDF: gabarito escrito depois do
modelo concorda com ele por construção.

| Caso | Dados | Gabarito | O que ele prova que os outros não provam |
|---|---|---|---|
| 1. Varejo, geral | `data/bcc_varejo_saboia2020.xlsx` | `bcc_varejo_VRS_saboia2020.csv` | o caso maior, e o único com output indesejável tratado fora do modelo |
| 2. Varejo, agrupamento 2 | `data/bcc_varejo_grupo2_saboia2020.xlsx` | `bcc_varejo_grupo2_VRS_saboia2020.csv` e `bcc_varejo_grupo2_alvos_saboia2020.csv` | a fronteira muda quando o conjunto de DMUs muda, e é a única tabela de alvos inteira |
| 3. IES | `data/ccr_bcc_ies_freitasalves2016.xlsx` | `bcc_ies_VRS_freitasalves2016.csv` | outro setor, sem indesejável nenhum, e o único com lambda publicado |
| 4. Navios | `data/DMUs_Inputs_Outputs.xlsx`, a base de sempre | `bcc_navios_VRS_ferreira2024.csv` | roda na base que a ferramenta já carrega, a mesma da DDF |

As planilhas novas têm uma segunda aba, "Fonte", com a referência completa, a tabela de
onde os dados saíram e o modelo que o trabalho rodou. A tela lê a primeira aba, e a
segunda não atrapalha.

**Como ler os arquivos.** As colunas `modelo`, `tipo_retorno`, `orientacao` e `fonte` se
repetem em toda linha, como nos arquivos da DDF. A eficiência fica como a fonte publica: em
porcentagem com duas casas no varejo e nas IES (coluna `eficiencia_publicada_pct`), e entre
0 e 1 com duas casas nos navios (coluna `eficiencia_publicada`). Os benchmarks vêm separados
por ponto e vírgula, porque há nomes de IES com espaço, e a unidade eficiente tem a si
mesma como referência. No caso 3, a coluna `lambdas_publicados` traz os pesos na mesma ordem
das referências, com quatro casas.

**Os três cuidados, um por fonte:**

- **Varejo:** as devoluções são output indesejável, e o trabalho as tratou pelo método MLT,
  fora do modelo: o inverso vezes 1000 entra como output desejável. A planilha traz as duas
  colunas, a original e o inverso. Para reproduzir a fonte, o inverso entra como output e a
  original fica de fora. Nos alvos da Tabela 5, as devoluções aparecem na escala original,
  desinvertidas pelo autor.
- **Navios:** o gás queimado entra como **input**, e não como indesejável. É o que Ferreira
  fez na Tabela 11, e é o que permite conferir o BCC antes de o tratamento do indesejável
  existir, na quinzena 5. Desde 09/10/2026 o mesmo gabarito confere também o tratamento
  "input": com o gás marcado como indesejável e tratado como input, os 23 índices e as
  referências batem, em `tests/test_tratamento_indesejavel.py`.
- **IES:** é o único caso com lambda publicado, então é ele que confere o peso de cada
  referência, e não só o conjunto.

**Os quatro casos publicam só a orientação a outputs.** Nenhum dos três trabalhos rodou o
BCC orientado a inputs. A consequência está na seção seguinte.

### A orientação a inputs não tem gabarito externo, 25/09/2026

**O BCC orientado a inputs NÃO foi validado contra número publicado.** Quem escrever que
"o BCC foi validado" precisa dizer que isso vale para a orientação a outputs. No BCC o
índice muda com a orientação, então os números dos quatro casos não servem para a outra.
Em 21/09/2026 a Profa. Lidia disse que a conferência sai desses mesmos trabalhos, sem
dizer como. **Em 09/10/2026 ficou decidido que basta conferir por propriedade**, que é o
que está feito abaixo. Os mesmos dados não serão rodados no SIAD orientados a inputs.

O que está conferido, nas quatro bases, em `tests/test_fonte_bcc.py`:

| O que | Vale porque |
|---|---|
| o conjunto de eficientes sem folga é o mesmo nas duas orientações | a fronteira é a mesma; a orientação escolhe a direção do movimento até ela |
| o índice fica entre 0 e 1, e vale 1 exatamente para as que o índice diz eficientes | é a definição do índice radial |
| os alvos das eficientes sem folga são os valores observados | uma unidade que já está na fronteira não se move |

E, fora dos testes, os thetas das quatro bases foram comparados com uma PL montada à parte,
fora do pandea, com diferença zero. Isso confere que o código resolve a PL que diz
resolver, e não que a PL é a que o SIAD resolveria.

**A eficiência fraca aparece nestas bases.** No agrupamento 2 do varejo, as filiais 039,
044 e 048 têm 15 funcionários, o menor número do grupo. Orientadas a inputs, não há como
usar menos, e o índice sai 1; mas elas têm folga nos outputs, e orientadas a outputs o
índice fica entre 81% e 85%. A coluna "eficiente" do resultado as marca como eficientes,
como o contrato avisa que faz, e a folga aparece ao lado. Por isso a primeira propriedade
da tabela fala em eficientes sem folga: com a coluna "eficiente" sozinha, ela não vale.

### A conferência independente, 24/09/2026

Antes de entrar aqui, os arquivos foram lidos por um BCC orientado a outputs, em duas fases,
montado em PuLP fora do pandea. É a mesma conferência de 15/09, agora feita sobre os
arquivos desta pasta e não sobre as notas de leitura, e estendida ao caso dos navios, que
não tinha sido refeito até hoje.

| Caso | Resultado |
|---|---|
| 1. Varejo, geral | 45 índices e 33 conjuntos de benchmarks, todos iguais |
| 2. Varejo, agrupamento 2 | 34 índices e os benchmarks, todos iguais; alvos, ver abaixo |
| 3. IES | 69 índices, 69 conjuntos de referências e todos os lambdas, com diferença máxima de 0,0001 |
| 4. Navios | 23 índices e 23 conjuntos de benchmarks, todos iguais |

**O inverso das devoluções está gravado com três casas, e isso é inferência.** Com o inverso
em precisão total, 78 dos 79 índices do varejo batem, e a filial 005 da avaliação geral
calcula 95,20496%, que arredonda para 95,20, contra 95,21 publicado. Com o inverso arredondado
para três casas, batem os 79. Com duas casas ou com uma, passam a divergir de seis a
quatorze. O trabalho diz que o inverso foi multiplicado por 1000, mas não diz com quantas
casas; a conclusão de que foram três vem só dessa conta.

**Os alvos do agrupamento 2 batem em 123 das 125 células.** As duas que sobram são
devoluções, na escala original: a filial 022 calcula 85,236 contra 85,23 publicado, e a 028
calcula 138,622 contra 138,63. É a única coluna que o SIAD não publica diretamente. O autor
desinverteu o alvo à mão, e cada passo a mais é mais um arredondamento. A tolerância dessa
coluna precisa ser de 0,01, e não de meia unidade da última casa.

**Um detalhe para quem escrever o teste.** Três alvos caem exatamente no meio da última casa,
como 59,555 publicado como 59,56. O `round` do Python arredonda esses casos para o par, e o
número em ponto flutuante nem sempre é o que parece, então o teste deve comparar a diferença
com 0,005 mais uma folga pequena, e não comparar o arredondado com o publicado.

**E outro, do mesmo tipo.** As filiais do varejo se chamam 001 a 048, e a planilha guarda
esse código como texto. O `ler_dados` devolve o número 1, e não "001", porque o
`pd.read_excel` converte em número o texto que parece número. Os gabaritos guardam "001",
como a fonte publica, então o teste precisa completar os zeros antes de comparar. O motor
não foi mexido na T2; a conversão fica anotada para quando o leitor for revisto.

## O gabarito do CCR, 09/10/2026

Entrou antes do código do CCR, pelo mesmo motivo dos outros: gabarito escrito depois do
modelo concorda com ele por construção. É a T1 da quinzena 5.

| Caso | Dados | Gabarito |
|---|---|---|
| IES | `data/ccr_bcc_ies_freitasalves2016.xlsx`, a mesma base do caso 3 do BCC | `ccr_ies_CRS_freitasalves2016.csv` |

Os 69 índices vêm da Tabela 7 de Freitas Alves (2016), transcritos da nota
`areas/dea/gabarito-ccr-ies.md` do repositório de trabalho, em porcentagem com duas casas
(coluna `eficiencia_publicada_pct`). As colunas `modelo`, `tipo_retorno`, `orientacao` e
`fonte` se repetem em toda linha, como nos outros arquivos.

**Não há benchmarks nem lambdas.** O Anexo II do trabalho publica os pesos só para o BCC.
Para o CCR, o que se confere é o índice e o conjunto de eficientes: FACAMP, UFABC e UFJF.

**O índice vale para as duas orientações.** Em CRS o índice orientado a inputs é o mesmo
orientado a outputs, então este arquivo confere os dois. Os alvos mudam com a orientação, e
não estão aqui.

**A relação com o BCC.** O caso 3 do BCC roda sobre os mesmos dados. Com os dois arquivos,
dá para conferir que o índice do BCC nunca fica abaixo do índice do CCR, e que as 3
eficientes do CCR estão entre as 6 do BCC.

### A conferência independente, 09/10/2026

Antes de entrar aqui, o arquivo foi lido por um CCR orientado a outputs, em PuLP, montado
fora do pandea e alimentado pela planilha desta pasta `data/`.

| O que | Resultado |
|---|---|
| as 69 DMUs | as mesmas nos dois arquivos |
| as 3 eficientes | o mesmo conjunto |
| 68 índices | arredondados a duas casas, iguais ao publicado |
| ANHANGUERA-Campinas | calcula 84,34497 contra 84,35 publicado |

**A ANHANGUERA-Campinas cai no meio da última casa.** O índice calculado fica 0,00503 ponto
percentual abaixo do publicado, 0,00003 além da meia casa. Arredondado, dá 84,34. Com a nota
do Enade de seis casas do Anexo I (35,145745 em vez de 35,14574), calcula 84,34498, e não
muda. A explicação provável é que o SIAD calculou com os dados em mais casas do que a
Tabela 6 publica, e com o índice tão perto de 84,345, uma diferença na sexta casa do dado
basta para mudar o arredondamento. Isso é inferência: o trabalho não diz com quantas casas
os dados entraram no SIAD.

**Consequência para o teste do CCR.** Com a tolerância de meia casa do `test_fonte_bcc.py`
(`MEIA_CASA = 0.005 + 1e-6`), esta linha falha. **Decidido em 09/10/2026, por Julia:** ela
fica como exceção com nome, em `EXCECOES` no `tests/test_fonte_ccr.py`, com o motivo e a
diferença que tem hoje, e as outras 68 seguem a meia casa. Uma tolerância maior para todas
esconderia uma diferença parecida em outra unidade. Um teste à parte confere que ela
continua fora da meia casa, para a exceção não ficar cobrindo o que não precisa.

### O que o motor reproduz, 09/10/2026

Com o CCR no motor (T2 da quinzena 5), `tests/test_fonte_ccr.py` confere:

| O que | Resultado |
|---|---|
| 69 índices, orientados a outputs e a inputs | 68 na meia casa, e a ANHANGUERA-Campinas na exceção |
| as 3 eficientes, nas duas orientações | o mesmo conjunto da fonte |
| índice igual nas duas orientações | nas quatro bases do BCC |
| índice do BCC maior ou igual ao do CCR | nas quatro bases |
| eficientes do CCR contidas nas do BCC | nas quatro bases |
| alvos das eficientes sem folga iguais aos observados | nas quatro bases, nas duas orientações |

## O tratamento "inverso" contra o varejo, 09/10/2026

É a T5 da quinzena 5. Com as devoluções marcadas como output indesejável e o tratamento
"inverso", o BCC orientado a outputs reproduz Saboia Junior (2020), que rodou o mesmo
modelo com 1000/b. A conferência está em `tests/test_tratamento_indesejavel.py`.

| O que | Resultado |
|---|---|
| 79 índices, Tabelas 2 e 4 | 78 na meia casa; a filial 005 da base geral na exceção nomeada |
| alvos, contra uma coluna média(b)/b feita à mão | iguais, diferença abaixo de 1e-9, nos dois modelos e nas duas orientações |
| folga das devoluções | nunca negativa |

**A filial 005 é exceção com nome, por decisão de Julia em 09/10/2026.** O motor calcula em
precisão total, e a fonte gravou o inverso com três casas. Com precisão total, a 005 sai
95,20496 contra 95,21 publicado. É a mesma diferença registrada em 24/09 na seção do BCC.

**A Tabela 5 não é conferida por este caminho.** O arredondamento a três casas da fonte
move o alvo das devoluções em até 0,0075 (filial 028: 138,6218 com três casas, 138,6143
em precisão total) e o de produtos vendidos da filial 004 em 0,0053 (73,2047 contra
73,21). A Tabela 5 continua conferida em `test_fonte_bcc.py`, que usa a coluna de três
casas da planilha, como a fonte.

**O motor usa média(b)/b, e não 1/b.** Na teoria a constante não muda o índice radial. Na
conta muda: com devoluções entre 50 e 170, 1/b fica perto de 0,007, e a tolerância do
solver passava a pesar. Com 1/b apareciam folgas de -0,002 nas devoluções e alvos 0,011
longe da fonte. Com a média, a coluna fica perto de 1 e os dois problemas somem. O alvo
ainda depende da constante na quinta casa, porque a segunda fase maximiza a soma das
folgas, e essa soma muda com a escala da coluna. Por isso o teste de identidade usa a
mesma constante do motor.

**Zero e negativo.** O inverso é recusado na entrada quando a coluna tem valor zero ou
negativo (`utils.conferir_inverso_possivel`), com a indicação do tratamento "input" ou da
DDF. Decisão de Julia em 09/10/2026: trocar o zero por um número pequeno faria o resultado
depender do número escolhido (Scheel, 2001).

