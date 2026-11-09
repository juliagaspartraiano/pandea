r"""
test_formula_da_eficiencia.py: o cabeçalho da eficiência mostra a conta certa

Este arquivo faz parte das FERRAMENTAS DE TRABALHO, e não do sistema.
Lugar definitivo dele no projeto: tests/test_formula_da_eficiencia.py

O que ele confere: pedido da Profa. Lidia em 09/11/2026, a coluna de
eficiência da DDF traz no cabeçalho a conta que converteu o beta (β), na tela,
no Excel e no relatório. A conta muda com a direção, então o teste roda as
três direções e confere que o cabeçalho e o número embaixo dele concordam.

Como rodar:

    uv run pytest tests/test_formula_da_eficiencia.py
"""

import io
from pathlib import Path

import pandas as pd
import pytest

from pandea.contrato import ConfiguracaoDEA
from pandea.core import calcular
from pandea.io import ler_dados, resultado_em_excel


RAIZ = Path(__file__).resolve().parent.parent
NAVIOS = RAIZ / "data" / "DMUs_Inputs_Outputs.xlsx"

CUSTO = "Custos operacionais ($)"
PARADA = "Tempo de parada (dias)"
GAS = "Quantidade de gás queimado (mmscf)"
BARRIS = "Quantidade de barris produzidos"

CONTAS = {
    "(1−β)/(1+β)": lambda b: (1 - b) / (1 + b),
    "1/(1+β)": lambda b: 1 / (1 + b),
    "1−β": lambda b: 1 - b,
}


@pytest.fixture(scope="module")
def tabela():
    return ler_dados(NAVIOS)


def rodar(tabela, orientadas):
    return calcular(tabela, ConfiguracaoDEA(
        coluna_id="DMU",
        inputs=[CUSTO, PARADA],
        outputs_bons=[BARRIS],
        outputs_indesejaveis=[GAS],
        modelo="ddf",
        tipo_retorno="VRS",
        variaveis_orientadas=orientadas,
    ))


@pytest.mark.parametrize("orientadas, formula", [
    (None, "(1−β)/(1+β)"),
    ([BARRIS], "1/(1+β)"),
    ([GAS, CUSTO], "1−β"),
])
def test_o_cabecalho_e_o_numero_concordam(tabela, orientadas, formula):
    resultado = rodar(tabela, orientadas)

    assert resultado.formula_da_eficiencia == formula
    assert resultado.nome_da_eficiencia() == f"eficiência = {formula}"
    assert formula in resultado.como_ler_o_indice()

    indices = resultado.indices.dropna(subset=["indice_eficiencia"])
    esperado = indices["indice_eficiencia"].map(CONTAS[formula])
    assert (indices["eficiencia"] - esperado).abs().max() < 1e-12


def test_o_excel_leva_o_beta_e_a_conta_no_cabecalho(tabela):
    resultado = rodar(tabela, None)
    abas = pd.read_excel(io.BytesIO(resultado_em_excel(resultado)), sheet_name=None)

    colunas = list(abas["indices"].columns)
    assert "Beta (β)" in colunas
    assert "eficiência = (1−β)/(1+β)" in colunas


def test_os_radiais_nao_tem_conta(tabela):
    resultado = calcular(tabela, ConfiguracaoDEA(
        coluna_id="DMU", inputs=[CUSTO, PARADA], outputs_bons=[BARRIS],
        outputs_indesejaveis=[GAS], modelo="bcc", tipo_retorno="VRS",
        orientacao="outputs", tratamento_indesejavel="input",
    ))
    assert resultado.formula_da_eficiencia is None
    assert resultado.nome_da_eficiencia() == "eficiência"
