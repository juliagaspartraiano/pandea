# Instantâneos

Fotografia do que o motor devolve além do índice: **folgas, alvos e benchmarks**. Existe
para acusar mudança quando o cálculo for reorganizado.

**Isto não é gabarito, e a diferença importa.** Gabarito, no vocabulário do projeto, é o
que prova correção: os números reproduzem um resultado publicado por outra pessoa. Um
instantâneo prova apenas que nada mudou desde o dia em que foi gravado.

**Ressalva registrada em 16/09/2026**, para ninguém se enganar: os arquivos de `gabaritos/`
também são, hoje, instantâneos. Eles guardam a rodada de 24/08 do próprio notebook, e não um
resultado externo. A DDF ainda não foi conferida contra trabalho publicado; o BCC e o CCR já
foram. Os nomes das duas pastas ficam como estão, porque `gabaritos/` é o lugar onde o
resultado externo da DDF vai entrar quando existir.

**A regra desta pasta é a mesma da outra: arquivo gravado não se regenera.** Se o motor
mudar e o instantâneo for regravado junto, ele passa a concordar com o código por
construção, e deixa de servir para alguma coisa. Quando um número aqui precisar mudar de
verdade, entra arquivo novo, com a data e o motivo, e o antigo fica.

## O que tem aqui

| Arquivo | Conteúdo | Linhas |
|---|---|---|
| `ddf_navios_CRS_folgas.csv` | uma linha por DMU, uma coluna por variável | 23 |
| `ddf_navios_CRS_alvos.csv` | uma linha por DMU, uma coluna por variável | 23 |
| `ddf_navios_CRS_benchmarks.csv` | uma linha por par DMU e referência | 41 |
| `ddf_navios_VRS_folgas.csv` | uma linha por DMU, uma coluna por variável | 23 |
| `ddf_navios_VRS_alvos.csv` | uma linha por DMU, uma coluna por variável | 23 |
| `ddf_navios_VRS_benchmarks.csv` | uma linha por par DMU e referência | 45 |

As colunas `modelo` e `tipo_retorno` se repetem em toda linha, como nos gabaritos, para que
o arquivo diga sozinho o que ele é.

Gravados em **16/09/2026**, a partir do commit `285bae1`, no meio da quinzena 3, com a T4
ainda por fazer. **O momento é o que os torna úteis:** é a T4 que tira as 700 linhas da DDF
de `core.py` e as põe em módulo próprio, e é ela que eles vigiam.

## Como foram produzidos

Pela porta única, `calcular`, que é a que devolve as quatro gavetas do resultado. O código
fica aqui escrito, e não como script pronto para rodar, pelo mesmo motivo da outra pasta: um
script convida a ser executado de novo depois de uma mudança no motor, que é exatamente o
que não pode acontecer.

```python
tabela = limpar_nomes_colunas(ler_dados("data/DMUs_Inputs_Outputs.xlsx"))
config = ConfiguracaoDEA(
    coluna_id="DMU",
    inputs=["Custos operacionais ($)", "Tempo de parada (dias)"],
    outputs_bons=["Quantidade de barris produzidos"],
    outputs_indesejaveis=["Quantidade de gás queimado (mmscf)"],
    modelo="ddf",
    tipo_retorno="CRS",   # e depois "VRS"
    orientacao="simultanea",
)
resultado = calcular(tabela, config)
# resultado.folgas, resultado.alvos e resultado.benchmarks, cada um em um arquivo,
# com as colunas modelo e tipo_retorno inseridas na frente, e gravados assim:
#
#     tabela.to_csv(caminho, index=False, float_format=lambda x: repr(float(x)))
```

**As duas linhas de precisão, que custaram meia hora e não são decoração.** Na gravação, o
`float_format` acima obriga o arquivo a guardar a casa decimal inteira; sem ele o pandas
escreve 9.704618552 no lugar de 9.704618552000001. Na leitura, o teste usa
`pd.read_csv(..., float_precision="round_trip")`, porque o leitor rápido do pandas corta
casas mesmo quando o arquivo as tem. Faltando qualquer uma das duas, a conferência acusa
diferença que não existe no cálculo, e quem for investigar vai procurar no motor um erro que
está no CSV.

## Para que servem

`tests/test_instantaneo_ddf.py` compara as seis tabelas célula a célula, exigindo igualdade
exata. São 6 das 10 conferências que o `pytest` roda.

Quando a T4 terminar, estes arquivos respondem à única pergunta que importa naquele dia:
mudou alguma coisa além do lugar do código?
