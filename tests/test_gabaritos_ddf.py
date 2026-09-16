r"""
test_gabaritos_ddf.py: a conferência automática da DDF

Este arquivo faz parte das FERRAMENTAS DE TRABALHO, e não do sistema.
Lugar definitivo dele no projeto: tests/test_gabaritos_ddf.py

O que ele faz, em uma frase: roda a base de navios pelo motor, do jeito que
sempre foi rodada, e compara os 23 índices com os arquivos de `gabaritos/`,
que guardam uma rodada já conferida.

Por que ele existe: a quinzena 3 move o cálculo de lugar. Mover 700 linhas sem
mexer em número é o tipo de coisa que dá errado em silêncio, e a única defesa
é ter, antes de começar, um comando que diz passou ou não passou.

**A exigência aqui é diferença zero, e não diferença pequena.** Os dois
gabaritos saíram do próprio motor, com todas as casas decimais, então qualquer
diferença é mudança de comportamento, e não arredondamento. Gabarito de fonte
externa é outra história, e a `gabaritos/README.md` explica a diferença.

As duas portas do cálculo são conferidas separadamente, porque são dois
caminhos que podem divergir:

    calcular_ddf(dados, retornos)   a porta que os notebooks usam
    calcular(tabela, config)        a porta única, que a tela usa

Como rodar:

    .venv\Scripts\activate
    pytest
"""

from pathlib import Path

import pandas as pd
import pytest

from pandea.contrato import ConfiguracaoDEA
from pandea.core import calcular, calcular_ddf
from pandea.io import ler_dados
from pandea.utils import classificar_variaveis, limpar_nomes_colunas


RAIZ = Path(__file__).resolve().parent.parent
BASE = RAIZ / "data" / "DMUs_Inputs_Outputs.xlsx"
PASTA_GABARITOS = RAIZ / "gabaritos"

# A configuração da base de navios, escrita uma vez. É a mesma da célula
# "EDITE AQUI" do notebook 00 e a mesma que gerou os gabaritos em 01/09, e
# está copiada na `gabaritos/README.md`. Se ela mudar aqui, o teste deixa de
# conferir o que os arquivos guardam.
COLUNA_ID = "DMU"
INPUTS = ["Custos operacionais ($)", "Tempo de parada (dias)"]
OUTPUTS_BONS = ["Quantidade de barris produzidos"]
OUTPUTS_INDESEJAVEIS = ["Quantidade de gás queimado (mmscf)"]

TIPOS_DE_RETORNO = ["CRS", "VRS"]


@pytest.fixture(scope="module")
def tabela():
    """A base de navios lida uma vez só, e reaproveitada pelos quatro testes."""
    return limpar_nomes_colunas(ler_dados(BASE))


def ler_gabarito(tipo_retorno):
    """O arquivo guardado, com as colunas modelo, tipo_retorno, DMU, beta e situacao."""
    # Ver a nota do test_instantaneo_ddf.py: o leitor padrão do pandas corta
    # casas decimais, e aqui a exigência é diferença zero.
    return pd.read_csv(
        PASTA_GABARITOS / f"ddf_navios_{tipo_retorno}.csv",
        float_precision="round_trip",
    )


def conferir_contra_o_gabarito(calculado, tipo_retorno, porta):
    """
    Compara uma tabela de DMU, beta e situacao com o gabarito do tipo de retorno.

    `calculado` precisa ter as colunas DMU, beta e situacao. A comparação é
    feita por DMU, e não por posição na tabela, para que uma mudança de ordem
    não apareça como erro de número.

    A mensagem de falha mostra linha a linha qual DMU divergiu e por quanto,
    que é o motivo de o pytest ter sido escolhido no lugar do unittest.
    """
    gabarito = ler_gabarito(tipo_retorno)

    faltando = sorted(set(gabarito["DMU"]) - set(calculado["DMU"]))
    sobrando = sorted(set(calculado["DMU"]) - set(gabarito["DMU"]))
    assert not faltando, (
        f"[{porta}, {tipo_retorno}] o cálculo não devolveu estas unidades, "
        f"que estão no gabarito: {faltando}"
    )
    assert not sobrando, (
        f"[{porta}, {tipo_retorno}] o cálculo devolveu unidades que o "
        f"gabarito não tem: {sobrando}"
    )

    junto = gabarito.merge(
        calculado, on="DMU", suffixes=("_gabarito", "_calculado")
    )
    junto["diferenca"] = junto["beta_gabarito"] - junto["beta_calculado"]

    divergentes = junto[
        (junto["diferenca"] != 0)
        | (junto["situacao_gabarito"] != junto["situacao_calculado"])
    ]

    assert divergentes.empty, (
        f"[{porta}, {tipo_retorno}] {len(divergentes)} de {len(junto)} "
        f"unidades saíram diferentes do gabarito de 01/09:\n"
        + divergentes[
            [
                "DMU",
                "beta_gabarito",
                "beta_calculado",
                "diferenca",
                "situacao_gabarito",
                "situacao_calculado",
            ]
        ].to_string(index=False)
    )


@pytest.mark.parametrize("tipo_retorno", TIPOS_DE_RETORNO)
def test_gabarito_pela_porta_do_notebook(tabela, tipo_retorno):
    """Os 23 índices, calculados como o notebook calcula."""
    dados = classificar_variaveis(
        tabela,
        coluna_id=COLUNA_ID,
        inputs=INPUTS,
        outputs_bons=OUTPUTS_BONS,
        outputs_indesejaveis=OUTPUTS_INDESEJAVEIS,
    )
    calculado = calcular_ddf(dados, retornos=tipo_retorno)

    conferir_contra_o_gabarito(calculado, tipo_retorno, porta="calcular_ddf")


@pytest.mark.parametrize("tipo_retorno", TIPOS_DE_RETORNO)
def test_gabarito_pela_porta_unica(tabela, tipo_retorno):
    """Os mesmos 23 índices, calculados como a tela calcula."""
    config = ConfiguracaoDEA(
        coluna_id=COLUNA_ID,
        inputs=INPUTS,
        outputs_bons=OUTPUTS_BONS,
        outputs_indesejaveis=OUTPUTS_INDESEJAVEIS,
        modelo="ddf",
        tipo_retorno=tipo_retorno,
        orientacao="simultanea",
    )
    resultado = calcular(tabela, config)

    # A porta única devolve o índice na coluna "indice_eficiencia", que é o
    # nome comum aos três modelos. Na DDF esse índice é o beta, e é com esse
    # nome que o gabarito o guarda.
    calculado = resultado.indices.rename(
        columns={"indice_eficiencia": "beta"}
    )[["DMU", "beta", "situacao"]]

    conferir_contra_o_gabarito(calculado, tipo_retorno, porta="calcular")

    # O tipo de retorno que saiu no resultado é o que de fato foi usado, e
    # nesta base nada é transladado, então ele tem de ser o pedido. Se um dia
    # a translação entrar aqui, o gabarito de CRS estaria comparando uma
    # rodada VRS, e o teste passaria dizendo o contrário do que acontece.
    assert resultado.configuracao.tipo_retorno == tipo_retorno
