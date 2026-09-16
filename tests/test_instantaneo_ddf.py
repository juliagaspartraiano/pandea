r"""
test_instantaneo_ddf.py: o vigia das folgas, dos alvos e dos benchmarks

Este arquivo faz parte das FERRAMENTAS DE TRABALHO, e não do sistema.
Lugar definitivo dele no projeto: tests/test_instantaneo_ddf.py

**Este teste cobre outra parte do resultado que o `test_gabaritos_ddf.py`, e
é esse o motivo de serem dois arquivos.** O outro compara os 23 índices; este
compara folgas, alvos e benchmarks, contra um instantâneo gravado em 16/09/2026.

Os dois provam a mesma coisa: AUSÊNCIA DE MUDANÇA. Quem prova que o número está
certo é a conferência contra o Projeto Final de onde a base de navios saiu,
feita em 16/09/2026 e descrita na `gabaritos/README.md`: os 23 índices batem nas
duas casas publicadas. Estas folgas, em particular, não foram conferidas contra
nada: o instantâneo não diz que estão certas, diz que continuam as mesmas. É o
suficiente para o que ele vigia, que é a T4 da quinzena 3: mover 700 linhas de
lugar sem mexer em número.

Por isso ele foi gravado ANTES da T4. Gravado depois, concordaria com o código
por construção, e não vigiaria nada.

Como rodar:

    .venv\Scripts\activate
    pytest
"""

from pathlib import Path

import pandas as pd
import pytest

from pandea.contrato import ConfiguracaoDEA
from pandea.core import calcular
from pandea.io import ler_dados
from pandea.utils import limpar_nomes_colunas


RAIZ = Path(__file__).resolve().parent.parent
BASE = RAIZ / "data" / "DMUs_Inputs_Outputs.xlsx"
PASTA_INSTANTANEOS = RAIZ / "instantaneos"

COLUNA_ID = "DMU"
INPUTS = ["Custos operacionais ($)", "Tempo de parada (dias)"]
OUTPUTS_BONS = ["Quantidade de barris produzidos"]
OUTPUTS_INDESEJAVEIS = ["Quantidade de gás queimado (mmscf)"]

TIPOS_DE_RETORNO = ["CRS", "VRS"]
GAVETAS = ["folgas", "alvos", "benchmarks"]


@pytest.fixture(scope="module")
def tabela():
    return limpar_nomes_colunas(ler_dados(BASE))


def calcular_navios(tabela, tipo_retorno):
    config = ConfiguracaoDEA(
        coluna_id=COLUNA_ID,
        inputs=INPUTS,
        outputs_bons=OUTPUTS_BONS,
        outputs_indesejaveis=OUTPUTS_INDESEJAVEIS,
        modelo="ddf",
        tipo_retorno=tipo_retorno,
        orientacao="simultanea",
    )
    return calcular(tabela, config)


def ler_instantaneo(tipo_retorno, gaveta):
    """
    O arquivo gravado, sem as duas colunas de identificação.

    `modelo` e `tipo_retorno` se repetem em toda linha para que o arquivo diga
    sozinho o que ele é, como na pasta `gabaritos/`. Elas não entram na
    comparação porque não saem do cálculo: são carimbo, e não resultado.
    """
    caminho = PASTA_INSTANTANEOS / f"ddf_navios_{tipo_retorno}_{gaveta}.csv"

    # float_precision="round_trip" não é detalhe: sem ele o leitor rápido do
    # pandas devolve 9.704618552 para um arquivo que guarda 9.704618552000001,
    # e a comparação exata acusaria diferença que não existe no cálculo.
    return pd.read_csv(caminho, float_precision="round_trip").drop(
        columns=["modelo", "tipo_retorno"]
    )


@pytest.mark.parametrize("tipo_retorno", TIPOS_DE_RETORNO)
@pytest.mark.parametrize("gaveta", GAVETAS)
def test_instantaneo_continua_igual(tabela, gaveta, tipo_retorno):
    """Folgas, alvos e benchmarks, comparados célula a célula com 16/09."""
    guardado = ler_instantaneo(tipo_retorno, gaveta)
    calculado = getattr(calcular_navios(tabela, tipo_retorno), gaveta)

    assert list(calculado.columns) == list(guardado.columns), (
        f"[{gaveta}, {tipo_retorno}] as colunas mudaram.\n"
        f"guardadas: {list(guardado.columns)}\n"
        f"agora:     {list(calculado.columns)}"
    )
    assert len(calculado) == len(guardado), (
        f"[{gaveta}, {tipo_retorno}] o número de linhas mudou: "
        f"{len(guardado)} guardadas, {len(calculado)} agora"
    )

    # A comparação é feita na ordem em que as linhas saem, e não por chave:
    # em benchmarks a mesma DMU aparece em várias linhas, uma por referência,
    # e a ordem faz parte do que se quer vigiar.
    diferentes = calculado.reset_index(drop=True).compare(
        guardado.reset_index(drop=True)
    )

    assert diferentes.empty, (
        f"[{gaveta}, {tipo_retorno}] {len(diferentes)} linha(s) mudaram em "
        f"relação ao instantâneo de 16/09. A coluna 'self' é o valor de agora "
        f"e a 'other' é o guardado:\n{diferentes.to_string()}"
    )
