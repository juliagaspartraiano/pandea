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

**Onde estão esses dois gabaritos**, já conferidos em 15/09/2026, no repositório de trabalho
(`JuliaOS`) e não neste:

| Modelo | Fonte | Nota de leitura |
|---|---|---|
| BCC | Saboia Junior (UFF, 2020), 45 filiais de varejo | `areas/dea/gabarito-bcc-varejo.md` |
| CCR | Freitas Alves (UFF, 2016), 69 cursos de engenharia | `areas/dea/gabarito-ccr-ies.md` |

As duas notas transcrevem os dados e os resultados publicados, porque os PDFs ficam fora do
git. O caso do CCR traz também um BCC sobre os mesmos dados, o que dá, de quebra, como
conferir que o índice do BCC nunca fica abaixo do índice do CCR.
