r"""
test_tratamento_indesejavel.py: o output indesejável nos modelos radiais

Este arquivo faz parte das FERRAMENTAS DE TRABALHO, e não do sistema.
Lugar definitivo dele no projeto: tests/test_tratamento_indesejavel.py

A regra é de 21/08/2026, com a Profa. Lidia: o BCC e o CCR não tratam output
indesejável, e quem os escolhe com uma coluna indesejável tem de dizer o que
fazer com ela. São duas alternativas, nenhuma padrão:

    "input"     a coluna vai para o lado dos inputs e é minimizada com eles
    "inverso"   a coluna vira 1/b e entra como output desejável

O "input" calcula desde 09/10/2026, na T4 da quinzena 5. O "inverso" é a T5, e
até lá é recusado com mensagem.

O que se confere do "input":

    1. contra fonte publicada: os navios com o gás marcado como indesejável
       reproduzem a Tabela 11 de Ferreira (2024), que rodou o BCC com o gás
       como input. É o mesmo gabarito de `test_fonte_bcc.py`, chegando por
       outro caminho;
    2. por identidade: marcar a coluna como indesejável e tratá-la como input
       dá o mesmo número que marcá-la como input, nos dois modelos e nas duas
       orientações. É isso que cobre o CCR, que não tem gabarito com
       indesejável;
    3. o resultado guarda a coluna como indesejável: folga e alvo dela saem
       com o nome dela, e não somem dentro dos inputs.

Como rodar:

    uv run pytest
"""

import pandas as pd
import pytest

from pandea.contrato import ConfiguracaoDEA
from pandea.core import calcular
from pandea.io import ler_dados
from pandea.utils import limpar_nomes_colunas, motivo_sem_tratamento_do_indesejavel

from test_fonte_bcc import CORTE_DE_LAMBDA, MEIA_CASA, RAIZ, numero

INPUTS = ["Custos operacionais ($)", "Tempo de parada (dias)"]
BONS = ["Quantidade de barris produzidos"]
GAS = "Quantidade de gás queimado (mmscf)"
VARIAVEIS = INPUTS + BONS + [GAS]

RETORNO = {"bcc": "VRS", "ccr": "CRS"}


@pytest.fixture(scope="module")
def tabela():
    return limpar_nomes_colunas(ler_dados(RAIZ / "data" / "DMUs_Inputs_Outputs.xlsx"))


def com_tratamento(tabela, modelo, orientacao, tratamento="input"):
    return calcular(tabela, ConfiguracaoDEA(
        coluna_id="DMU",
        inputs=INPUTS,
        outputs_bons=BONS,
        outputs_indesejaveis=[GAS],
        modelo=modelo,
        tipo_retorno=RETORNO[modelo],
        orientacao=orientacao,
        tratamento_indesejavel=tratamento,
    ))


def gas_como_input(tabela, modelo, orientacao):
    return calcular(tabela, ConfiguracaoDEA(
        coluna_id="DMU",
        inputs=INPUTS + [GAS],
        outputs_bons=BONS,
        outputs_indesejaveis=[],
        modelo=modelo,
        tipo_retorno=RETORNO[modelo],
        orientacao=orientacao,
    ))


# ===========================================================================
# 1. CONTRA A FONTE: a Tabela 11 de Ferreira (2024)
# ===========================================================================


def test_input_reproduz_a_tabela_11_de_ferreira(tabela):
    resultado = com_tratamento(tabela, "bcc", "outputs")
    publicado = pd.read_csv(RAIZ / "gabaritos" / "bcc_navios_VRS_ferreira2024.csv", dtype=str)
    indices = resultado.indices.set_index("DMU")["indice_eficiencia"]

    referencias = {}
    for _, linha in resultado.benchmarks.iterrows():
        if linha["lambda"] >= CORTE_DE_LAMBDA:
            referencias.setdefault(linha["DMU"], []).append(linha["referencia"])

    divergentes = []
    for _, linha in publicado.iterrows():
        dmu = linha["DMU"]
        if abs(indices[dmu] - numero(linha["eficiencia_publicada"])) > MEIA_CASA:
            divergentes.append(f"  {dmu}: índice {indices[dmu]:.4f}, fonte {linha['eficiencia_publicada']}")
        if sorted(referencias.get(dmu, [])) != sorted(linha["benchmarks_publicados"].split(";")):
            divergentes.append(
                f"  {dmu}: referências {sorted(referencias.get(dmu, []))}, "
                f"fonte {linha['benchmarks_publicados']}"
            )

    assert len(publicado) == 23
    assert not divergentes, "Diferente da Tabela 11:\n" + "\n".join(divergentes)


# ===========================================================================
# 2. POR IDENTIDADE: indesejável tratado como input é o mesmo que input
# ===========================================================================


@pytest.fixture(
    scope="module",
    params=[("bcc", "outputs"), ("bcc", "inputs"), ("ccr", "outputs"), ("ccr", "inputs")],
    ids=lambda p: f"{p[0]}-{p[1]}",
)
def dois_caminhos(request, tabela):
    modelo, orientacao = request.param
    return (
        f"{modelo} a {orientacao}",
        com_tratamento(tabela, modelo, orientacao),
        gas_como_input(tabela, modelo, orientacao),
    )


def test_indices_iguais_pelos_dois_caminhos(dois_caminhos):
    nome, tratado, como_input = dois_caminhos
    diferenca = (
        tratado.indices.set_index("DMU")["indice_eficiencia"]
        - como_input.indices.set_index("DMU")["indice_eficiencia"]
    ).abs().max()
    assert diferenca <= 1e-9, f"{nome}: índices diferentes, até {diferenca}"


@pytest.mark.parametrize("gaveta", ["folgas", "alvos"])
def test_folgas_e_alvos_iguais_pelos_dois_caminhos(dois_caminhos, gaveta):
    """
    Inclusive os do gás. Isso confere o sinal da folga: na gaveta "ruins" ela
    sai positiva quando o alvo é menor que o observado, como a de um input.
    """
    nome, tratado, como_input = dois_caminhos
    a = getattr(tratado, gaveta).set_index("DMU")[VARIAVEIS]
    b = getattr(como_input, gaveta).set_index("DMU")[VARIAVEIS]
    diferenca = (a - b).abs().max().max()
    assert diferenca <= 1e-9, f"{nome}: {gaveta} diferentes, até {diferenca}"


def test_benchmarks_iguais_pelos_dois_caminhos(dois_caminhos):
    nome, tratado, como_input = dois_caminhos
    a = tratado.benchmarks.set_index(["DMU", "referencia"])["lambda"]
    b = como_input.benchmarks.set_index(["DMU", "referencia"])["lambda"]
    assert set(a.index) == set(b.index), f"{nome}: referências diferentes"
    assert (a - b.reindex(a.index)).abs().max() <= 1e-9


# ===========================================================================
# 3. O RESULTADO GUARDA A COLUNA COMO INDESEJÁVEL
# ===========================================================================


def test_a_configuracao_guarda_o_tratamento(tabela):
    """O tratamento viaja com o resultado, como a regra de 21/08 pede."""
    resultado = com_tratamento(tabela, "ccr", "outputs")
    assert resultado.configuracao.outputs_indesejaveis == [GAS]
    assert resultado.configuracao.tratamento_indesejavel == "input"


def test_o_gas_sai_com_o_proprio_nome_em_folgas_e_alvos(tabela):
    resultado = com_tratamento(tabela, "bcc", "inputs")
    for gaveta in (resultado.folgas, resultado.alvos):
        assert list(gaveta.columns) == ["DMU"] + VARIAVEIS
        assert gaveta[GAS].notna().all()


def test_a_inputs_o_gas_e_reduzido_junto(tabela):
    """
    A inputs, o fator radial reduz os inputs, e o gás é um deles: o alvo do gás
    nunca passa do observado. A outputs, o gás só se move por folga.
    """
    observado = tabela.set_index("DMU")[GAS]
    for orientacao in ("inputs", "outputs"):
        alvos = com_tratamento(tabela, "bcc", orientacao).alvos.set_index("DMU")[GAS]
        assert (alvos <= observado + 1e-6).all(), orientacao


# ===========================================================================
# O "INVERSO" AINDA NÃO CALCULA
# ===========================================================================


@pytest.mark.parametrize("modelo", ["bcc", "ccr"])
def test_inverso_e_recusado_com_mensagem(tabela, modelo):
    with pytest.raises(NotImplementedError) as erro:
        com_tratamento(tabela, modelo, "outputs", tratamento="inverso")

    mensagem = str(erro.value)
    assert "'inverso'" in mensagem
    assert "quinzena 5" in mensagem
    assert "'input'" in mensagem
    assert "DDF" in mensagem


def test_a_frase_conhece_o_tratamento():
    colunas = [GAS]
    assert motivo_sem_tratamento_do_indesejavel("bcc", colunas, "input") is None
    assert motivo_sem_tratamento_do_indesejavel("ccr", colunas, "input") is None
    assert motivo_sem_tratamento_do_indesejavel("bcc", colunas, "inverso") is not None
    # Sem tratamento é a frase da tela, que ainda não oferece a escolha.
    assert "marcar essa coluna como input" in motivo_sem_tratamento_do_indesejavel(
        "ccr", colunas
    )
