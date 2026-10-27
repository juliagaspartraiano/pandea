r"""
test_fonte_ddf_navios.py: a DDF conferida contra a fonte publicada

Este arquivo faz parte das FERRAMENTAS DE TRABALHO, e não do sistema.
Lugar definitivo dele no projeto: tests/test_fonte_ddf_navios.py

**Este teste prova CORREÇÃO.** Compara o motor com número publicado por outra
pessoa, e não com ele mesmo, e é o que responde se o cálculo está certo.

A fonte é o Projeto Final de onde a base de navios saiu: FERREIRA, João Pedro de
Sousa Soares Castanhola. *Análise de eficiência produtiva de navios de uma
empresa petrolífera no Brasil.* UFF, 2024, orientado pela Profa. Lidia Angulo
Meza. A Tabela 8 dele é o `data/DMUs_Inputs_Outputs.xlsx`, com os dados já
normalizados por variável. O trabalho roda duas DDF, as duas em VRS:

    DDF 2   Tabela 19   aumentar os barris e reduzir o gás, a direção padrão
    DDF 1   Tabela 15   só reduzir o gás

A DDF 2 é conferida desde 16/09/2026. A DDF 1 entrou na T1 da quinzena 7
(27/10/2026): é a direção escolhida por variável, que existe desde 21/09, e é
o único caso publicado dela.

**A conversão de escala.** O trabalho publica eficiência entre 0 e 1, e o motor
devolve o β. O trabalho converte as duas DDF pela mesma fórmula, a equação 16
dele, citando Caiado et al. (2020):

    eficiência = (1 - β) / (1 + β)

Sem ela as duas tabelas parecem discordar em quase toda linha, e foi por isso
que a conferência da DDF 2 demorou de 24/08 a 16/09 para acontecer.

**Esta não é a conversão que a tela usa na DDF 1.** A coluna de eficiência que
entrou em 23/10/2026 (`ddf.eficiencia_do_beta`) converte conforme a direção, e
para a direção que só reduz usa 1 - β. Na unidade B, a tela mostra 0,58 e o
trabalho publica 0,41, os dois do mesmo β. O que este arquivo confere é o β,
pela fórmula do trabalho; a coluna da tela é outra pergunta, levada à Profa.
Lidia (decisão 1 do plano da quinzena 7).

**A tolerância aqui é de arredondamento, e não diferença zero**, porque a fonte
publica duas casas decimais. É o mesmo critério dos gabaritos do BCC e do CCR.
Ver `gabaritos/README.md`.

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

COLUNA_ID = "DMU"
INPUTS = ["Custos operacionais ($)", "Tempo de parada (dias)"]
OUTPUTS_BONS = ["Quantidade de barris produzidos"]
OUTPUTS_INDESEJAVEIS = ["Quantidade de gás queimado (mmscf)"]

# Os dois casos publicados. A direção None é a padrão do PANDEA, todos os
# outputs, que é a DDF 2 do trabalho.
CASOS = {
    "DDF 2": {
        "fonte": RAIZ / "gabaritos" / "ddf_navios_VRS_ferreira2024.csv",
        "tabela": "Tabela 19",
        "variaveis_orientadas": None,
    },
    "DDF 1": {
        "fonte": RAIZ / "gabaritos" / "ddf1_navios_VRS_ferreira2024.csv",
        "tabela": "Tabela 15",
        "variaveis_orientadas": OUTPUTS_INDESEJAVEIS,
    },
}

# Lambda menor que isto não é referência para a fonte. O SIAD e o Lindo, que
# produziram as tabelas do trabalho, cortam valores nessa ordem de grandeza; o
# PANDEA corta em 1e-6. Sem este corte, a DMU O da DDF 2 apareceria com uma
# referência a mais, de λ 0,000046, e a diferença seria de exibição, não de
# solução.
CORTE_DE_LAMBDA = 1e-4

# Referências em que a fonte e o cálculo discordam por motivo conhecido, com o
# conjunto que o cálculo deve dar. Exceção nomeada, e não tolerância, para que
# o motivo fique escrito ao lado.
#
# DDF 1, unidade J: a Tabela 15 lista E e W, e o cálculo dá E, T e W, com λ de
# T igual a 0,506. Só com E e W, o melhor β da J é 0,068, que daria eficiência
# 0,87; o trabalho publica 0,72, que é o β de 0,162 que só se alcança com T.
# O índice publicado confirma o cálculo, e a lista publicada perdeu a T.
# Conferido em 27/10/2026, resolvendo a PL da J restrita a E e W.
EXCECOES_DE_REFERENCIA = {
    ("DDF 1", "J"): ["E", "T", "W"],
}


@pytest.fixture(scope="module", params=list(CASOS))
def caso(request):
    return {"nome": request.param, **CASOS[request.param]}


@pytest.fixture(scope="module")
def resultado(caso):
    tabela = limpar_nomes_colunas(ler_dados(BASE))
    config = ConfiguracaoDEA(
        coluna_id=COLUNA_ID,
        inputs=INPUTS,
        outputs_bons=OUTPUTS_BONS,
        outputs_indesejaveis=OUTPUTS_INDESEJAVEIS,
        modelo="ddf",
        tipo_retorno="VRS",
        orientacao="simultanea",
        variaveis_orientadas=caso["variaveis_orientadas"],
    )
    return calcular(tabela, config)


@pytest.fixture(scope="module")
def publicado(caso):
    tabela = pd.read_csv(caso["fonte"])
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


def test_indices_batem_com_a_fonte(caso, resultado, publicado):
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
        f"A {caso['nome']} deixou de reproduzir a {caso['tabela']} de Ferreira "
        f"(2024) em {len(divergentes)} de {len(publicado)} unidades:\n"
        + "\n".join(divergentes)
    )


def test_eficientes_sao_as_mesmas_oito(resultado, publicado):
    """As 8 unidades que a fonte dá como eficientes nas duas DDF: A, D, E, I, R, S, T, W."""
    calculadas = set(
        resultado.indices.loc[resultado.indices["eficiente"], COLUNA_ID]
    )
    da_fonte = {dmu for dmu, (eficiencia, _) in publicado.items() if eficiencia == 1.00}

    assert calculadas == da_fonte, (
        f"conjunto de eficientes diferente.\n"
        f"a mais no cálculo: {sorted(calculadas - da_fonte)}\n"
        f"a mais na fonte:   {sorted(da_fonte - calculadas)}"
    )


def test_benchmarks_batem_com_a_fonte(caso, resultado, publicado):
    """As referências de cada unidade, acima do corte de λ que a fonte usa."""
    calculados = {}
    for _, linha in resultado.benchmarks.iterrows():
        if linha["lambda"] >= CORTE_DE_LAMBDA:
            calculados.setdefault(linha[COLUNA_ID], []).append(linha["referencia"])

    divergentes = []
    for dmu, (_, referencias_da_fonte) in publicado.items():
        meus = sorted(calculados.get(dmu, []))
        esperadas = EXCECOES_DE_REFERENCIA.get((caso["nome"], dmu), referencias_da_fonte)
        if meus != esperadas:
            divergentes.append(
                f"  {dmu}: cálculo {meus or '(nenhuma)'}, fonte {referencias_da_fonte}"
            )

    assert not divergentes, (
        f"{len(divergentes)} de {len(publicado)} conjuntos de referências "
        f"diferentes da {caso['tabela']} de Ferreira (2024), {caso['nome']}:\n"
        + "\n".join(divergentes)
    )
