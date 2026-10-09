r"""
test_fonte_ccr.py: o CCR conferido contra a fonte publicada e contra o BCC

Este arquivo faz parte das FERRAMENTAS DE TRABALHO, e não do sistema.
Lugar definitivo dele no projeto: tests/test_fonte_ccr.py

Como `test_fonte_bcc.py`, este teste prova CORREÇÃO. O caso publicado é um só:

    cursos de engenharia, 69        Freitas Alves (2016), Tabela 7

Calculado no SIAD, em CCR orientado a outputs, num Projeto Final da UFF
orientado pela Profa. Lidia. A fonte, os dados e o que o caso cobre estão em
`gabaritos/README.md`, na seção "O gabarito do CCR".

**Em CRS o índice não muda com a orientação**, então os 69 índices publicados
conferem o CCR orientado a outputs e o orientado a inputs. É a diferença para o
BCC, cuja orientação a inputs só é conferida por propriedade.

**A tolerância é a do BCC, meia unidade da última casa, com uma exceção
nomeada.** A ANHANGUERA-Campinas calcula 84,34497 e a fonte publica 84,35: fica
0,00003 além da meia casa. A explicação provável está na `gabaritos/README.md`.
Por decisão de Julia em 09/10/2026, ela fica como exceção com nome, e as outras
68 seguem a meia casa. Uma tolerância maior para todas esconderia uma diferença
parecida em outra unidade.

A segunda metade do arquivo confere o que a teoria garante nas quatro bases do
BCC, que são as que o projeto tem com resultado publicado: o índice igual nas
duas orientações, o BCC nunca abaixo do CCR, e as eficientes do CCR contidas nas
do BCC.

Como rodar:

    uv run pytest
"""

import pandas as pd
import pytest

from pandea.contrato import ConfiguracaoDEA
from pandea.core import calcular
from pandea.io import ler_dados
from pandea.utils import limpar_nomes_colunas

# As bases, a tolerância e as duas funções de leitura são as do BCC, e não uma
# cópia: se um cuidado com a fonte mudar lá, vale aqui também.
from test_fonte_bcc import (
    CASOS,
    MEIA_CASA,
    RAIZ,
    fortemente_eficientes,
    nome_da_dmu,
    numero,
)

GABARITO_CCR = "ccr_ies_CRS_freitasalves2016.csv"

# A unidade que fica além da meia casa, com o motivo e a diferença que ela tem
# hoje. Se a diferença crescer, o teste reprova: a exceção cobre esta
# diferença, e não qualquer uma.
EXCECOES = {
    "ANHANGUERA-Campinas": (
        "calcula 84,34497 contra 84,35 publicado; o índice fica no meio da "
        "última casa, e o SIAD provavelmente usou os dados com mais casas do "
        "que a Tabela 6 publica",
        0.0051,
    ),
}


def rodar(caso, modelo, orientacao="outputs"):
    tabela = limpar_nomes_colunas(ler_dados(RAIZ / "data" / caso["base"]))
    config = ConfiguracaoDEA(
        coluna_id=caso["coluna_id"],
        inputs=caso["inputs"],
        outputs_bons=caso["outputs"],
        outputs_indesejaveis=[],
        modelo=modelo,
        tipo_retorno="VRS" if modelo == "bcc" else "CRS",
        orientacao=orientacao,
    )
    return calcular(tabela, config)


def indices(resultado, caso):
    coluna = caso["coluna_id"]
    return {
        nome_da_dmu(linha[coluna], coluna): linha["indice_eficiencia"]
        for _, linha in resultado.indices.iterrows()
    }


# ===========================================================================
# CONTRA A FONTE: os 69 cursos, nas duas orientações
# ===========================================================================


@pytest.fixture(scope="module")
def publicado():
    return pd.read_csv(RAIZ / "gabaritos" / GABARITO_CCR, dtype=str)


@pytest.fixture(scope="module", params=["outputs", "inputs"])
def ccr_ies(request):
    return request.param, rodar(CASOS["ies"], "ccr", request.param)


def test_indices_batem_com_a_fonte(ccr_ies, publicado):
    orientacao, resultado = ccr_ies
    calculados = indices(resultado, CASOS["ies"])

    divergentes = []
    for _, linha in publicado.iterrows():
        calculado = calculados[linha["DMU"]] * 100
        _, tolerancia = EXCECOES.get(linha["DMU"], (None, MEIA_CASA))
        if abs(calculado - numero(linha["eficiencia_publicada_pct"])) > tolerancia:
            divergentes.append(
                f"  {linha['DMU']}: calculado {calculado:.5f}, "
                f"fonte {linha['eficiencia_publicada_pct']}"
            )

    assert len(calculados) == len(publicado) == 69
    assert not divergentes, (
        f"CCR a {orientacao}: {len(divergentes)} de 69 índices fora do "
        f"arredondamento da fonte:\n" + "\n".join(divergentes)
    )


def test_a_excecao_continua_sendo_excecao(publicado):
    """
    A ANHANGUERA-Campinas continua fora da meia casa.

    Se um dia ela passar a caber, a exceção deixou de ser necessária, e alguma
    coisa mudou no motor ou nos dados. Melhor descobrir e tirar a exceção do
    que deixá-la cobrindo o que não precisa.
    """
    calculados = indices(rodar(CASOS["ies"], "ccr"), CASOS["ies"])
    da_fonte = publicado.set_index("DMU")["eficiencia_publicada_pct"]

    for dmu in EXCECOES:
        diferenca = abs(calculados[dmu] * 100 - numero(da_fonte[dmu]))
        assert diferenca > MEIA_CASA, (
            f"{dmu} passou a caber na meia casa ({diferenca:.5f}). "
            f"Tirar a exceção de EXCECOES e da gabaritos/README.md."
        )


def test_eficientes_sao_as_da_fonte(ccr_ies, publicado):
    orientacao, resultado = ccr_ies
    calculadas = set(resultado.indices.loc[resultado.indices["eficiente"], "DMU"])
    da_fonte = set(
        publicado.loc[publicado["eficiencia_publicada_pct"].map(numero) == 100, "DMU"]
    )

    assert da_fonte == {"FACAMP", "UFABC", "UFJF"}
    assert calculadas == da_fonte, (
        f"CCR a {orientacao}: conjunto de eficientes diferente.\n"
        f"a mais no cálculo: {sorted(calculadas - da_fonte)}\n"
        f"a mais na fonte:   {sorted(da_fonte - calculadas)}"
    )


# ===========================================================================
# POR PROPRIEDADE: o que a teoria garante, nas quatro bases
# ===========================================================================


@pytest.fixture(scope="module", params=list(CASOS))
def tres_rodadas(request):
    caso = CASOS[request.param]
    return (
        request.param,
        caso,
        rodar(caso, "ccr", "outputs"),
        rodar(caso, "ccr", "inputs"),
        rodar(caso, "bcc", "outputs"),
    )


def test_indice_do_ccr_e_o_mesmo_nas_duas_orientacoes(tres_rodadas):
    """Em CRS, theta é exatamente 1/phi: a orientação não muda o índice."""
    nome, caso, a_outputs, a_inputs, _ = tres_rodadas
    de_outputs, de_inputs = indices(a_outputs, caso), indices(a_inputs, caso)

    diferentes = [
        f"  {dmu}: a outputs {de_outputs[dmu]:.8f}, a inputs {de_inputs[dmu]:.8f}"
        for dmu in de_outputs
        if abs(de_outputs[dmu] - de_inputs[dmu]) > 1e-6
    ]
    assert not diferentes, (
        f"{nome}: índice do CCR muda com a orientação:\n" + "\n".join(diferentes)
    )


def test_eficientes_do_ccr_sao_as_mesmas_nas_duas_orientacoes(tres_rodadas):
    nome, caso, a_outputs, a_inputs, _ = tres_rodadas
    coluna = caso["coluna_id"]
    assert fortemente_eficientes(a_outputs, coluna) == fortemente_eficientes(
        a_inputs, coluna
    ), f"{nome}: eficientes sem folga diferentes entre as orientações"


def test_indice_do_ccr_fica_entre_0_e_1(tres_rodadas):
    """E vale 1 exatamente para as que o índice diz eficientes."""
    nome, _, a_outputs, a_inputs, _ = tres_rodadas
    for resultado in (a_outputs, a_inputs):
        tabela = resultado.indices
        assert tabela["indice_eficiencia"].notna().all(), f"{nome}: unidade sem índice"
        assert ((tabela["indice_eficiencia"] > 0) & (tabela["indice_eficiencia"] <= 1)).all()
        assert (tabela.loc[tabela["eficiente"], "indice_eficiencia"] == 1.0).all()


def test_bcc_nunca_fica_abaixo_do_ccr(tres_rodadas):
    """
    A fronteira de retornos constantes é mais exigente que a de retornos
    variáveis, então o índice do BCC é maior ou igual ao do CCR em toda
    unidade. Freitas Alves (2016) mostra isso nas 69 IES; aqui vale nas quatro
    bases.
    """
    nome, caso, ccr, _, bcc = tres_rodadas
    de_ccr, de_bcc = indices(ccr, caso), indices(bcc, caso)

    abaixo = [
        f"  {dmu}: CCR {de_ccr[dmu]:.6f}, BCC {de_bcc[dmu]:.6f}"
        for dmu in de_ccr
        if de_bcc[dmu] < de_ccr[dmu] - 1e-9
    ]
    assert not abaixo, f"{nome}: BCC abaixo do CCR:\n" + "\n".join(abaixo)


def test_eficientes_do_ccr_estao_entre_as_do_bcc(tres_rodadas):
    nome, caso, ccr, _, bcc = tres_rodadas
    coluna = caso["coluna_id"]
    do_ccr = set(ccr.indices.loc[ccr.indices["eficiente"], coluna])
    do_bcc = set(bcc.indices.loc[bcc.indices["eficiente"], coluna])

    assert do_ccr <= do_bcc, (
        f"{nome}: eficientes no CCR que não são no BCC: {sorted(do_ccr - do_bcc)}"
    )


def test_alvos_das_eficientes_sao_os_valores_observados(tres_rodadas):
    """Uma unidade que já está na fronteira não se move, nas duas orientações."""
    nome, caso, a_outputs, a_inputs, _ = tres_rodadas
    coluna = caso["coluna_id"]
    tabela = limpar_nomes_colunas(ler_dados(RAIZ / "data" / caso["base"]))
    variaveis = caso["inputs"] + caso["outputs"]
    observados = tabela.set_index(coluna)[variaveis]

    for resultado in (a_outputs, a_inputs):
        eficientes = sorted(fortemente_eficientes(resultado, coluna))
        alvos = resultado.alvos.set_index(coluna).loc[eficientes, variaveis]
        diferenca = (alvos - observados.loc[eficientes]).abs()
        tolerancia = 1e-6 * observados.loc[eficientes].abs().clip(lower=1)
        assert (diferenca <= tolerancia).all().all(), (
            f"{nome}: eficiente com alvo diferente do observado:\n"
            f"{diferenca[(diferenca > tolerancia).any(axis=1)]}"
        )


# ===========================================================================
# CCR COM VARIÁVEL NEGATIVA: a recusa, agora pelo caminho inteiro
# ===========================================================================


def test_ccr_com_variavel_negativa_e_recusado_pelo_calcular():
    """
    A regra de 21/09/2026 tinha teste em `test_orientacao_e_negativos.py`,
    chamando a conferência direto, porque o CCR parava antes, no passo 1, por
    não estar implementado. Agora ele passa do passo 1, e a recusa precisa
    acontecer no passo 3, com o motivo e a indicação de outro modelo.
    """
    tabela = limpar_nomes_colunas(ler_dados(RAIZ / "data" / "DMUs_Inputs_Outputs.xlsx"))
    barris = "Quantidade de barris produzidos"
    tabela["Lucro"] = tabela[barris] - tabela[barris].mean()

    config = ConfiguracaoDEA(
        coluna_id="DMU",
        inputs=["Custos operacionais ($)", "Tempo de parada (dias)"],
        outputs_bons=[barris, "Lucro"],
        outputs_indesejaveis=[],
        modelo="ccr",
        tipo_retorno="CRS",
        orientacao="outputs",
    )
    with pytest.raises(ValueError) as erro:
        calcular(tabela, config)

    mensagem = str(erro.value)
    assert "Lucro" in mensagem
    assert "VRS" in mensagem
    assert "DDF" in mensagem
