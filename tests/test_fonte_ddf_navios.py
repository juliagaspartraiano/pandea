r"""
test_fonte_ddf_navios.py: a DDF conferida contra a fonte publicada

Este arquivo faz parte das FERRAMENTAS DE TRABALHO, e não do sistema.
Lugar definitivo dele no projeto: tests/test_fonte_ddf_navios.py

**Este é o único teste do projeto que prova CORREÇÃO.** Os outros dois comparam
o motor com ele mesmo, em datas diferentes, e provam que nada mudou. Este
compara com número publicado por outra pessoa, e é o que responde se o cálculo
está certo.

A fonte é o Projeto Final de onde a base de navios saiu: FERREIRA, João Pedro de
Sousa Soares Castanhola. *Análise de eficiência produtiva de navios de uma
empresa petrolífera no Brasil.* UFF, 2024, orientado pela Profa. Lidia Angulo
Meza. A Tabela 8 dele é o `data/DMUs_Inputs_Outputs.xlsx`, com os dados já
normalizados por variável, e a Tabela 19 traz o modelo que ele chama de DDF 2,
com direção de aumentar os barris e reduzir o gás queimado, que é a mesma
formulação que o PANDEA calcula. Em VRS.

**A conversão de escala.** O trabalho publica eficiência entre 0 e 1, e o motor
devolve o β. A relação é:

    eficiência = (1 - β) / (1 + β)

Sem ela as duas tabelas parecem discordar em quase toda linha, e foi por isso
que esta conferência demorou de 24/08 a 16/09 para acontecer.

**A tolerância aqui é de arredondamento, e não diferença zero**, porque a fonte
publica duas casas decimais. É o mesmo critério que os gabaritos do BCC e do CCR
vão pedir quando esses modelos existirem. Ver `gabaritos/README.md`.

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
FONTE = RAIZ / "gabaritos" / "ddf_navios_VRS_ferreira2024.csv"

COLUNA_ID = "DMU"
INPUTS = ["Custos operacionais ($)", "Tempo de parada (dias)"]
OUTPUTS_BONS = ["Quantidade de barris produzidos"]
OUTPUTS_INDESEJAVEIS = ["Quantidade de gás queimado (mmscf)"]

# Lambda menor que isto não é referência para a fonte. O SIAD, que produziu as
# tabelas do trabalho, corta valores nessa ordem de grandeza; o PANDEA corta em
# 1e-6. Sem este corte, a DMU O apareceria com uma referência a mais, de λ
# 0,000046, e a diferença seria de exibição, não de solução.
CORTE_DE_LAMBDA = 1e-4


@pytest.fixture(scope="module")
def resultado():
    tabela = limpar_nomes_colunas(ler_dados(BASE))
    config = ConfiguracaoDEA(
        coluna_id=COLUNA_ID,
        inputs=INPUTS,
        outputs_bons=OUTPUTS_BONS,
        outputs_indesejaveis=OUTPUTS_INDESEJAVEIS,
        modelo="ddf",
        tipo_retorno="VRS",
        orientacao="simultanea",
    )
    return calcular(tabela, config)


@pytest.fixture(scope="module")
def publicado():
    tabela = pd.read_csv(FONTE)
    return {
        linha["DMU"]: (
            float(linha["eficiencia_publicada"].replace(",", ".")),
            sorted(str(linha["benchmarks_publicados"]).split()),
        )
        for _, linha in tabela.iterrows()
    }


def eficiencia_na_escala_da_fonte(beta):
    """O β do motor, convertido para a eficiência entre 0 e 1 que a fonte publica."""
    return (1 - beta) / (1 + beta)


def test_indices_batem_com_a_fonte(resultado, publicado):
    """Os 23 índices, nas duas casas decimais que o trabalho publica."""
    divergentes = []
    for _, linha in resultado.indices.iterrows():
        dmu = linha[COLUNA_ID]
        calculado = round(eficiencia_na_escala_da_fonte(linha["indice_eficiencia"]), 2)
        esperado = publicado[dmu][0]
        if calculado != esperado:
            divergentes.append(
                f"  {dmu}: β {linha['indice_eficiencia']:.4f} vira {calculado:.2f}, "
                f"e a fonte publica {esperado:.2f}"
            )

    assert not divergentes, (
        "A DDF deixou de reproduzir a Tabela 19 de Ferreira (2024) em "
        f"{len(divergentes)} de {len(publicado)} unidades:\n" + "\n".join(divergentes)
    )


def test_eficientes_sao_as_mesmas_oito(resultado, publicado):
    """As 8 unidades que a fonte dá como eficientes: A, D, E, I, R, S, T, W."""
    calculadas = set(
        resultado.indices.loc[resultado.indices["eficiente"], COLUNA_ID]
    )
    da_fonte = {dmu for dmu, (eficiencia, _) in publicado.items() if eficiencia == 1.00}

    assert calculadas == da_fonte, (
        f"conjunto de eficientes diferente.\n"
        f"a mais no cálculo: {sorted(calculadas - da_fonte)}\n"
        f"a mais na fonte:   {sorted(da_fonte - calculadas)}"
    )


def test_benchmarks_batem_com_a_fonte(resultado, publicado):
    """As referências de cada unidade, acima do corte de λ que a fonte usa."""
    calculados = {}
    for _, linha in resultado.benchmarks.iterrows():
        if linha["lambda"] >= CORTE_DE_LAMBDA:
            calculados.setdefault(linha[COLUNA_ID], []).append(linha["referencia"])

    divergentes = []
    for dmu, (_, referencias_da_fonte) in publicado.items():
        meus = sorted(calculados.get(dmu, []))
        if meus != referencias_da_fonte:
            divergentes.append(
                f"  {dmu}: cálculo {meus or '(nenhuma)'}, fonte {referencias_da_fonte}"
            )

    assert not divergentes, (
        f"{len(divergentes)} de {len(publicado)} conjuntos de referências "
        f"diferentes da Tabela 19 de Ferreira (2024):\n" + "\n".join(divergentes)
    )
