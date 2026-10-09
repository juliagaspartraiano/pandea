r"""
test_tratamento_indesejavel.py: o output indesejável nos modelos radiais

Este arquivo faz parte das FERRAMENTAS DE TRABALHO, e não do sistema.
Lugar definitivo dele no projeto: tests/test_tratamento_indesejavel.py

A regra é de 21/08/2026, com a Profa. Lidia: o BCC e o CCR não tratam output
indesejável, e quem os escolhe com uma coluna indesejável tem de dizer o que
fazer com ela. São duas alternativas, nenhuma padrão:

    "input"     a coluna vai para o lado dos inputs e é minimizada com eles
    "inverso"   a coluna vira 1/b e entra como output desejável

Os dois calculam desde 09/10/2026: o "input" entrou na T4 da quinzena 5, e o
"inverso" na T5, com seção própria no fim deste arquivo.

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

from test_fonte_bcc import CASOS, CORTE_DE_LAMBDA, MEIA_CASA, RAIZ, nome_da_dmu, numero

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
# O "INVERSO": a coluna vira 1/b e entra como output desejável
# ===========================================================================
# Conferido contra o varejo de Saboia Junior (2020), que rodou o BCC orientado
# a outputs com as devoluções transformadas em 1000/b. O motor usa outra
# constante (média(b)/b, ver `radial._resolver_radial`), e isso não muda o
# índice radial.
#
# O que se confere aqui:
#   - os 79 índices das Tabelas 2 e 4, com a filial 005 como exceção nomeada
#     (decisão de Julia em 09/10/2026, como a da ANHANGUERA-Campinas no CCR);
#   - os alvos, por identidade, contra uma coluna média(b)/b feita à mão e
#     marcada como output desejável: é o que confere a volta do alvo para a
#     escala da planilha. A constante é a mesma do motor de propósito. Com
#     1000/b o índice é o mesmo, mas o alvo pode diferir na quinta casa,
#     porque a segunda fase maximiza a soma das folgas, e essa soma depende da
#     escala da coluna.
# Os alvos contra a Tabela 5 não são conferidos por este caminho. A fonte
# gravou o inverso com três casas, e isso move o alvo das devoluções em até
# 0,0075 e o de produtos vendidos da filial 004 em 0,0053. A Tabela 5 continua
# conferida em `test_fonte_bcc.py`, que usa a coluna de três casas da planilha,
# como a fonte. Ver `gabaritos/README.md`.

VAREJO_BONS = ["Atendimentos (mil)", "Produtos vendidos (mil)", "Faturamento (normalizado)"]
DEVOLUCOES = "Devoluções"

EXCECOES_DO_INVERSO = {
    # (caso, filial): (motivo, diferença máxima aceita, em ponto percentual)
    ("varejo", "005"): (
        "calcula 95,20496 contra 95,21 publicado; só com o inverso arredondado "
        "a três casas, como a fonte gravou, o índice bate",
        0.0051,
    ),
}


def varejo(caso):
    return limpar_nomes_colunas(ler_dados(RAIZ / "data" / CASOS[caso]["base"]))


def com_inverso(tabela, modelo="bcc", orientacao="outputs"):
    return calcular(tabela, ConfiguracaoDEA(
        coluna_id="Filial",
        inputs=["Funcionários"],
        outputs_bons=VAREJO_BONS,
        outputs_indesejaveis=[DEVOLUCOES],
        modelo=modelo,
        tipo_retorno=RETORNO[modelo],
        orientacao=orientacao,
        tratamento_indesejavel="inverso",
    ))


def indices_em_pct(resultado):
    return {
        nome_da_dmu(d, "Filial"): v * 100
        for d, v in zip(resultado.indices["Filial"], resultado.indices["indice_eficiencia"])
    }


@pytest.mark.parametrize("caso", ["varejo", "varejo_grupo2"])
def test_inverso_reproduz_os_indices_de_saboia(caso):
    calculados = indices_em_pct(com_inverso(varejo(caso)))
    publicado = pd.read_csv(RAIZ / "gabaritos" / CASOS[caso]["gabarito"], dtype=str)

    divergentes = []
    for _, linha in publicado.iterrows():
        _, tolerancia = EXCECOES_DO_INVERSO.get((caso, linha["DMU"]), (None, MEIA_CASA))
        calculado = calculados[linha["DMU"]]
        if abs(calculado - numero(linha["eficiencia_publicada_pct"])) > tolerancia:
            divergentes.append(
                f"  {linha['DMU']}: calculado {calculado:.5f}, "
                f"fonte {linha['eficiencia_publicada_pct']}"
            )

    assert len(calculados) == len(publicado)
    assert not divergentes, f"{caso}: fora da fonte:\n" + "\n".join(divergentes)


def test_a_excecao_do_inverso_continua_sendo_excecao():
    """Se a 005 passar a caber na meia casa, a exceção sobrou."""
    calculados = indices_em_pct(com_inverso(varejo("varejo")))
    publicado = pd.read_csv(RAIZ / "gabaritos" / CASOS["varejo"]["gabarito"], dtype=str)
    da_fonte = publicado.set_index("DMU")["eficiencia_publicada_pct"]
    for caso, filial in EXCECOES_DO_INVERSO:
        assert caso == "varejo"
        assert abs(calculados[filial] - numero(da_fonte[filial])) > MEIA_CASA


@pytest.fixture(
    scope="module",
    params=[("bcc", "outputs"), ("bcc", "inputs"), ("ccr", "outputs"), ("ccr", "inputs")],
    ids=lambda p: f"{p[0]}-{p[1]}",
)
def inverso_e_conta_manual(request):
    """
    O tratamento "inverso" ao lado da mesma conta feita à mão: uma coluna
    média(b)/b, em precisão total, marcada como output desejável.
    """
    modelo, orientacao = request.param
    tabela = varejo("varejo_grupo2")
    manual = tabela.assign(**{"c/b": tabela[DEVOLUCOES].mean() / tabela[DEVOLUCOES]})
    feita_a_mao = calcular(manual, ConfiguracaoDEA(
        coluna_id="Filial",
        inputs=["Funcionários"],
        outputs_bons=VAREJO_BONS + ["c/b"],
        outputs_indesejaveis=[],
        modelo=modelo,
        tipo_retorno=RETORNO[modelo],
        orientacao=orientacao,
    ))
    return f"{modelo} a {orientacao}", com_inverso(tabela, modelo, orientacao), feita_a_mao


def test_indices_do_inverso_iguais_a_conta_manual(inverso_e_conta_manual):
    nome, inverso, manual = inverso_e_conta_manual
    diferenca = (
        inverso.indices.set_index("Filial")["indice_eficiencia"]
        - manual.indices.set_index("Filial")["indice_eficiencia"]
    ).abs().max()
    assert diferenca <= 1e-9, f"{nome}: índices diferentes, até {diferenca}"


def test_alvo_das_devolucoes_volta_a_escala_da_planilha(inverso_e_conta_manual):
    """O alvo de b é a constante dividida pelo alvo de c/b."""
    nome, inverso, manual = inverso_e_conta_manual
    c = varejo("varejo_grupo2")[DEVOLUCOES].mean()
    alvo = inverso.alvos.set_index("Filial")[DEVOLUCOES]
    esperado = c / manual.alvos.set_index("Filial")["c/b"]
    relativa = ((alvo - esperado) / esperado).abs().max()
    assert relativa <= 1e-9, f"{nome}: alvo das devoluções diferente, até {relativa:.2e}"


def test_alvos_dos_outros_iguais_a_conta_manual(inverso_e_conta_manual):
    nome, inverso, manual = inverso_e_conta_manual
    colunas = ["Funcionários"] + VAREJO_BONS
    a = inverso.alvos.set_index("Filial")[colunas]
    b = manual.alvos.set_index("Filial")[colunas]
    relativa = ((a - b).abs() / b.abs().clip(lower=1)).max().max()
    assert relativa <= 1e-9, f"{nome}: alvos diferentes, até {relativa:.2e}"


def test_folga_das_devolucoes_nunca_e_negativa(inverso_e_conta_manual):
    """
    A folga do indesejável é positiva quando o alvo é menor que o observado.
    Com 1/b na escala de 0,007, o solver deixava folgas de -0,002; é o que a
    escala média(b)/b resolveu.
    """
    nome, inverso, _ = inverso_e_conta_manual
    assert (inverso.folgas[DEVOLUCOES] >= -1e-9).all(), nome


# ===========================================================================
# O "INVERSO" COM ZERO OU NEGATIVO: recusado na entrada
# ===========================================================================


def test_inverso_com_zero_e_recusado():
    tabela = varejo("varejo_grupo2")
    tabela.loc[tabela.index[0], DEVOLUCOES] = 0

    with pytest.raises(ValueError) as erro:
        com_inverso(tabela)

    mensagem = str(erro.value)
    assert DEVOLUCOES in mensagem
    assert "zero" in mensagem
    assert "'input'" in mensagem
    assert "DDF" in mensagem


def test_inverso_com_negativo_e_recusado():
    """
    A coluna negativa chega transladada ao passo 3; a regra olha o valor da
    planilha, e não o deslocado.
    """
    tabela = varejo("varejo_grupo2")
    tabela.loc[tabela.index[0], DEVOLUCOES] = -5

    with pytest.raises(ValueError) as erro:
        com_inverso(tabela)
    assert DEVOLUCOES in str(erro.value)


def test_input_aceita_zero_na_coluna(tabela):
    """O zero só impede o inverso. O tratamento "input" segue a regra geral."""
    com_zero = tabela.copy()
    com_zero.loc[com_zero.index[0], GAS] = 0
    resultado = com_tratamento(com_zero, "bcc", "outputs")
    assert resultado.indices["indice_eficiencia"].notna().all()


def test_as_frases_conhecem_o_tratamento():
    from pandea.utils import colunas_que_impedem_o_inverso, motivo_do_bloqueio_do_inverso

    colunas = [GAS]
    for tratamento in ("input", "inverso"):
        assert motivo_sem_tratamento_do_indesejavel("bcc", colunas, tratamento) is None
        assert motivo_sem_tratamento_do_indesejavel("ccr", colunas, tratamento) is None
    # Sem tratamento é a frase da tela, que ainda não oferece a escolha (T6).
    assert "marcar essa coluna como input" in motivo_sem_tratamento_do_indesejavel(
        "ccr", colunas
    )

    exemplo = pd.DataFrame({"a": [1.0, 2.0], "b": [0.0, 3.0], "c": [-1.0, 2.0]})
    assert colunas_que_impedem_o_inverso(exemplo, ["a", "b", "c"]) == ["b", "c"]
    assert motivo_do_bloqueio_do_inverso("bcc", []) is None
