# Gabaritos

Resultados guardados de uma rodada que já foi conferida, usados para provar que uma mudança
no motor não alterou o número que ele devolve.

**A regra desta pasta: arquivo de gabarito não se regenera.** Se o motor mudar e o gabarito
for regravado junto, ele passa a concordar com o motor por construção, e deixa de servir
para alguma coisa. Quando um número aqui precisar mudar de verdade, entra arquivo novo, com
a data e o motivo, e o antigo fica.

## O que tem aqui

| Arquivo | Base | Modelo | Tipo de retorno | DMUs | Eficientes |
|---|---|---|---|---|---|
| `ddf_navios_VRS.csv` | `data/DMUs_Inputs_Outputs.xlsx` | DDF, orientação simultânea | VRS | 23 | 8 |
| `ddf_navios_CRS.csv` | `data/DMUs_Inputs_Outputs.xlsx` | DDF, orientação simultânea | CRS | 23 | 6 |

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
    insumos=["Custos operacionais ($)", "Tempo de parada (dias)"],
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
diferença zero. É a conferência de fechamento do Marco 1.

Na quinzena 3, sozinhos: estes arquivos viram o primeiro caso da conferência automática, que
roda a cada alteração no programa. A quinzena 5 completa o conjunto para os três modelos.
