r"""
test_fonte_bcc.py: o BCC conferido contra quatro fontes publicadas

Este arquivo faz parte das FERRAMENTAS DE TRABALHO, e não do sistema.
Lugar definitivo dele no projeto: tests/test_fonte_bcc.py

Como `test_fonte_ddf_navios.py`, este teste prova CORREÇÃO: compara o motor com
números publicados por outras pessoas, e não com ele mesmo. São quatro casos,
todos de Projetos Finais da UFF orientados pela Profa. Lidia e calculados no
SIAD, todos em BCC orientado a outputs:

    1. varejo, 45 filiais           Saboia Junior (2020), Tabela 2
    2. varejo, agrupamento 2, 34    Saboia Junior (2020), Tabelas 4 e 5
    3. cursos de engenharia, 69     Freitas Alves (2016), Tabela 9 e Anexo II
    4. navios, 23                   Ferreira (2024), Tabela 11

O que cada um prova que os outros não provam, os dados e os cuidados de cada
fonte estão em `gabaritos/README.md`.

**A tolerância é de arredondamento.** As fontes publicam duas casas, então o
número calculado tem de ficar a no máximo meia unidade da última casa do
publicado. A comparação é pela diferença, e não por `round`, porque há valores
que caem exatamente no meio da casa, e aí o `round` do Python e o do SIAD
podem ir para lados diferentes sem que nenhum dos dois esteja errado.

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

# Meia unidade da última casa publicada, mais a tolerância do solver: um alvo
# que é exatamente 44,165, publicado como 44,17, sai do PuLP como 44,1649999, e
# não pode reprovar por isso.
MEIA_CASA = 0.005 + 1e-6

# Lambda menor que isto não é referência para a fonte. O motivo é o mesmo do
# teste da DDF, e o valor é outro, porque aqui há como medi-lo:
#   - o Anexo II das IES publica lambdas com quatro casas, e os do motor diferem
#     deles em até 0,0001. É a precisão do SIAD no lambda;
#   - o menor lambda que as quatro fontes publicam é 0,0006 (FPI, referência
#     UFABC).
# O corte fica entre os dois. Sem ele, a unidade N dos navios apareceria com a
# referência E, de lambda 0,00012, que a Tabela 11 não lista: a diferença é de
# precisão, e não de solução. O PANDEA em si continua cortando em 1e-6.
CORTE_DE_LAMBDA = 5e-4

# A precisão do SIAD no lambda, medida contra o Anexo II das IES.
PRECISAO_DO_LAMBDA = 1e-4 + 1e-9

VAREJO_INPUTS = ["Funcionários"]
VAREJO_OUTPUTS = [
    "Atendimentos (mil)",
    "Inverso das devoluções (1000/b)",
    "Produtos vendidos (mil)",
    "Faturamento (normalizado)",
]

CASOS = {
    "varejo": dict(
        base="bcc_varejo_saboia2020.xlsx",
        gabarito="bcc_varejo_VRS_saboia2020.csv",
        coluna_id="Filial", inputs=VAREJO_INPUTS, outputs=VAREJO_OUTPUTS,
        escala=100, eficientes=12,
    ),
    "varejo_grupo2": dict(
        base="bcc_varejo_grupo2_saboia2020.xlsx",
        gabarito="bcc_varejo_grupo2_VRS_saboia2020.csv",
        coluna_id="Filial", inputs=VAREJO_INPUTS, outputs=VAREJO_OUTPUTS,
        escala=100, eficientes=9,
    ),
    "ies": dict(
        base="ccr_bcc_ies_freitasalves2016.xlsx",
        gabarito="bcc_ies_VRS_freitasalves2016.csv",
        coluna_id="DMU",
        inputs=["Nota do Enem dos ingressantes", "Docentes"],
        outputs=["Nota do Enade dos concluintes"],
        escala=100, eficientes=6,
    ),
    # O gás queimado entra como input, e não como indesejável: é o que
    # Ferreira fez na Tabela 11.
    "navios": dict(
        base="DMUs_Inputs_Outputs.xlsx",
        gabarito="bcc_navios_VRS_ferreira2024.csv",
        coluna_id="DMU",
        inputs=[
            "Custos operacionais ($)",
            "Tempo de parada (dias)",
            "Quantidade de gás queimado (mmscf)",
        ],
        outputs=["Quantidade de barris produzidos"],
        escala=1, eficientes=8,
    ),
}


def numero(texto):
    return float(str(texto).replace(",", "."))


def nome_da_dmu(valor, coluna_id):
    """
    O nome da unidade como a fonte o escreve.

    As filiais do varejo são 001 a 048, e o `ler_dados` as devolve como número:
    o `pd.read_excel` converte texto que parece número. O zero à esquerda volta
    aqui, para o nome bater com o gabarito.
    """
    if coluna_id == "Filial":
        return str(int(float(valor))).zfill(3)
    return str(valor)


def rodar(caso, orientacao="outputs"):
    tabela = limpar_nomes_colunas(ler_dados(RAIZ / "data" / caso["base"]))
    config = ConfiguracaoDEA(
        coluna_id=caso["coluna_id"],
        inputs=caso["inputs"],
        outputs_bons=caso["outputs"],
        outputs_indesejaveis=[],
        modelo="bcc",
        tipo_retorno="VRS",
        orientacao=orientacao,
    )
    return calcular(tabela, config)


@pytest.fixture(scope="module", params=list(CASOS))
def caso(request):
    dados = CASOS[request.param]
    publicado = pd.read_csv(RAIZ / "gabaritos" / dados["gabarito"], dtype=str)
    return request.param, dados, rodar(dados), publicado


def test_indices_batem_com_a_fonte(caso):
    nome, dados, resultado, publicado = caso
    coluna = "eficiencia_publicada_pct" if dados["escala"] == 100 else "eficiencia_publicada"
    calculados = {
        nome_da_dmu(linha[dados["coluna_id"]], dados["coluna_id"]): linha["indice_eficiencia"]
        for _, linha in resultado.indices.iterrows()
    }

    divergentes = []
    for _, linha in publicado.iterrows():
        calculado = calculados[linha["DMU"]] * dados["escala"]
        if abs(calculado - numero(linha[coluna])) > MEIA_CASA:
            divergentes.append(f"  {linha['DMU']}: calculado {calculado:.4f}, fonte {linha[coluna]}")

    assert len(calculados) == len(publicado)
    assert not divergentes, (
        f"{nome}: {len(divergentes)} de {len(publicado)} índices fora do "
        f"arredondamento da fonte:\n" + "\n".join(divergentes)
    )


def test_eficientes_sao_as_da_fonte(caso):
    nome, dados, resultado, publicado = caso
    coluna = "eficiencia_publicada_pct" if dados["escala"] == 100 else "eficiencia_publicada"
    calculadas = {
        nome_da_dmu(v, dados["coluna_id"])
        for v in resultado.indices.loc[resultado.indices["eficiente"], dados["coluna_id"]]
    }
    da_fonte = set(publicado.loc[publicado[coluna].map(numero) == dados["escala"], "DMU"])

    assert len(da_fonte) == dados["eficientes"]
    assert calculadas == da_fonte, (
        f"{nome}: conjunto de eficientes diferente.\n"
        f"a mais no cálculo: {sorted(calculadas - da_fonte)}\n"
        f"a mais na fonte:   {sorted(da_fonte - calculadas)}"
    )


def test_benchmarks_batem_com_a_fonte(caso):
    nome, dados, resultado, publicado = caso
    calculados = {}
    for _, linha in resultado.benchmarks.iterrows():
        if linha["lambda"] >= CORTE_DE_LAMBDA:
            dmu = nome_da_dmu(linha[dados["coluna_id"]], dados["coluna_id"])
            calculados.setdefault(dmu, []).append(nome_da_dmu(linha["referencia"], dados["coluna_id"]))

    divergentes = []
    for _, linha in publicado.iterrows():
        meus = sorted(calculados.get(linha["DMU"], []))
        da_fonte = sorted(linha["benchmarks_publicados"].split(";"))
        if meus != da_fonte:
            divergentes.append(f"  {linha['DMU']}: cálculo {meus or '(nenhuma)'}, fonte {da_fonte}")

    assert not divergentes, (
        f"{nome}: {len(divergentes)} de {len(publicado)} conjuntos de "
        f"referências diferentes da fonte:\n" + "\n".join(divergentes)
    )


def test_lambdas_das_ies_batem_com_o_anexo_ii():
    """O único caso com peso publicado, com quatro casas, na precisão do SIAD."""
    resultado = rodar(CASOS["ies"])
    publicado = pd.read_csv(RAIZ / "gabaritos" / CASOS["ies"]["gabarito"], dtype=str)
    calculados = {
        (linha["DMU"], linha["referencia"]): linha["lambda"]
        for _, linha in resultado.benchmarks.iterrows()
    }

    divergentes = []
    for _, linha in publicado.iterrows():
        referencias = linha["benchmarks_publicados"].split(";")
        pesos = linha["lambdas_publicados"].split(";")
        for referencia, peso in zip(referencias, pesos):
            meu = calculados.get((linha["DMU"], referencia), 0.0)
            if abs(meu - numero(peso)) > PRECISAO_DO_LAMBDA:
                divergentes.append(f"  {linha['DMU']} / {referencia}: {meu:.5f}, fonte {peso}")

    assert not divergentes, (
        f"{len(divergentes)} lambdas diferentes do Anexo II:\n" + "\n".join(divergentes)
    )


def test_alvos_do_agrupamento_2_batem_com_a_tabela_5():
    """
    Os alvos das 25 filiais ineficientes, nas cinco variáveis.

    As devoluções aparecem na fonte na escala original: o autor desinverteu o
    alvo do inverso, e esse passo feito à mão acrescenta um arredondamento. Por
    isso aquela coluna tolera 0,01, e as outras meia casa. Ver
    `gabaritos/README.md`.
    """
    dados = CASOS["varejo_grupo2"]
    resultado = rodar(dados)
    publicado = pd.read_csv(
        RAIZ / "gabaritos" / "bcc_varejo_grupo2_alvos_saboia2020.csv", dtype=str
    )
    alvos = {
        nome_da_dmu(linha["Filial"], "Filial"): linha
        for _, linha in resultado.alvos.iterrows()
    }

    comparacoes = [
        ("alvo_funcionarios", lambda a: a["Funcionários"], MEIA_CASA),
        ("alvo_atendimentos", lambda a: a["Atendimentos (mil)"], MEIA_CASA),
        ("alvo_devolucoes", lambda a: 1000 / a["Inverso das devoluções (1000/b)"], 0.01),
        ("alvo_produtos_vendidos", lambda a: a["Produtos vendidos (mil)"], MEIA_CASA),
        ("alvo_faturamento", lambda a: a["Faturamento (normalizado)"], MEIA_CASA),
    ]

    divergentes = []
    for _, linha in publicado.iterrows():
        alvo = alvos[linha["DMU"]]
        for coluna, calcular_valor, tolerancia in comparacoes:
            calculado = calcular_valor(alvo)
            if abs(calculado - numero(linha[coluna])) > tolerancia:
                divergentes.append(
                    f"  {linha['DMU']} {coluna}: calculado {calculado:.4f}, fonte {linha[coluna]}"
                )

    assert not divergentes, (
        f"{len(divergentes)} de {len(publicado) * 5} alvos diferentes da "
        f"Tabela 5:\n" + "\n".join(divergentes)
    )


# ===========================================================================
# A ORIENTAÇÃO A INPUTS: conferida por propriedade, e não por número
# ===========================================================================
# Nenhuma das três fontes publica o BCC orientado a inputs, e no BCC o índice
# muda com a orientação. Em 21/09/2026 a Profa. Lidia disse que a conferência
# sai desses mesmos trabalhos, sem dizer como, e a pergunta está nas
# pendências do briefing. Enquanto isso, o que se confere são três
# propriedades que a teoria garante, nas quatro bases. Ver `gabaritos/README.md`.


@pytest.fixture(scope="module", params=list(CASOS))
def duas_orientacoes(request):
    dados = CASOS[request.param]
    return request.param, dados, rodar(dados, "outputs"), rodar(dados, "inputs")


def fortemente_eficientes(resultado, coluna):
    """
    As unidades com índice 1 e nenhuma folga.

    A coluna "eficiente" do resultado olha só para o índice, e o contrato avisa
    disso: uma unidade pode ter índice 1 e ainda ter folga, o que se chama
    eficiência fraca. A propriedade de o conjunto não mudar com a orientação
    vale para as eficientes sem folga, e é com elas que os testes abaixo
    trabalham.

    O caso existe nas bases daqui. No agrupamento 2 do varejo, as filiais 039,
    044 e 048 têm 15 funcionários, o menor número do grupo. Orientadas a
    inputs, não há como usar menos, e o índice sai 1; mas elas têm folga nos
    outputs, e orientadas a outputs o índice fica entre 81% e 85%.
    """
    folgas = resultado.folgas.set_index(coluna)
    sem_folga = (folgas.abs() == 0).all(axis=1)
    eficientes = resultado.indices.set_index(coluna)["eficiente"]
    return set(eficientes[eficientes & sem_folga.reindex(eficientes.index)].index)


def test_a_eficiencia_fraca_do_agrupamento_2_aparece():
    """O caso das filiais 039, 044 e 048, descrito em fortemente_eficientes."""
    a_inputs = rodar(CASOS["varejo_grupo2"], "inputs")
    indices = a_inputs.indices.set_index("Filial")
    fracas = {39, 44, 48}

    assert indices.loc[list(fracas), "eficiente"].all()
    assert not fracas & fortemente_eficientes(a_inputs, "Filial")


def test_eficientes_sao_os_mesmos_nas_duas_orientacoes(duas_orientacoes):
    """A fronteira é a mesma; a orientação escolhe só a direção até ela."""
    nome, dados, a_outputs, a_inputs = duas_orientacoes
    coluna = dados["coluna_id"]

    def eficientes(resultado):
        return fortemente_eficientes(resultado, coluna)

    assert eficientes(a_inputs) == eficientes(a_outputs), (
        f"{nome}: eficientes diferentes entre as orientações.\n"
        f"só a inputs:  {sorted(eficientes(a_inputs) - eficientes(a_outputs))}\n"
        f"só a outputs: {sorted(eficientes(a_outputs) - eficientes(a_inputs))}"
    )


def test_indice_a_inputs_fica_entre_0_e_1(duas_orientacoes):
    """E vale 1 exatamente para as que o índice diz eficientes."""
    nome, _, _, a_inputs = duas_orientacoes
    indices = a_inputs.indices

    assert indices["indice_eficiencia"].notna().all(), f"{nome}: unidade sem índice"
    assert ((indices["indice_eficiencia"] > 0) & (indices["indice_eficiencia"] <= 1)).all()
    assert (indices.loc[indices["eficiente"], "indice_eficiencia"] == 1.0).all()
    assert (indices.loc[~indices["eficiente"], "indice_eficiencia"] < 1.0).all()


def test_alvos_das_eficientes_sao_os_valores_observados(duas_orientacoes):
    """
    Uma unidade que já está na fronteira não se move.

    Parece dizer o mesmo que a definição de "sem folga", e quase diz: o que
    este teste confere a mais é que o alvo, que sai da mistura das referências,
    fecha com o valor da planilha. Um lambda errado na eficiente apareceria
    aqui.
    """
    nome, dados, _, a_inputs = duas_orientacoes
    coluna = dados["coluna_id"]
    tabela = limpar_nomes_colunas(ler_dados(RAIZ / "data" / dados["base"]))
    variaveis = dados["inputs"] + dados["outputs"]
    observados = tabela.set_index(coluna)[variaveis]

    eficientes = sorted(fortemente_eficientes(a_inputs, coluna))
    alvos = a_inputs.alvos.set_index(coluna).loc[list(eficientes), variaveis]

    diferenca = (alvos - observados.loc[list(eficientes)]).abs()
    tolerancia = 1e-6 * observados.loc[list(eficientes)].abs().clip(lower=1)
    assert (diferenca <= tolerancia).all().all(), (
        f"{nome}: eficiente com alvo diferente do observado:\n"
        f"{diferenca[(diferenca > tolerancia).any(axis=1)]}"
    )


# ===========================================================================
# O BCC COM COLUNA INDESEJÁVEL: a saída dita, e não o erro
# ===========================================================================
# O tratamento é da quinzena 5. Até lá, o pedido é recusado com a frase de
# `utils.motivo_sem_tratamento_do_indesejavel`, que é a mesma que a tela mostra
# antes de calcular.


def test_bcc_com_indesejavel_diz_as_duas_saidas():
    tabela = limpar_nomes_colunas(ler_dados(RAIZ / "data" / "DMUs_Inputs_Outputs.xlsx"))
    config = ConfiguracaoDEA(
        coluna_id="DMU",
        inputs=["Custos operacionais ($)", "Tempo de parada (dias)"],
        outputs_bons=["Quantidade de barris produzidos"],
        outputs_indesejaveis=["Quantidade de gás queimado (mmscf)"],
        modelo="bcc", tipo_retorno="VRS", orientacao="outputs",
        tratamento_indesejavel="input",
    )
    with pytest.raises(NotImplementedError) as erro:
        calcular(tabela, config)

    mensagem = str(erro.value)
    assert "DDF" in mensagem
    assert "marcar essa coluna como input" in mensagem
    assert "quinzena 5" in mensagem


def test_a_frase_so_existe_para_modelo_radial_com_indesejavel():
    from pandea.utils import motivo_sem_tratamento_do_indesejavel

    assert motivo_sem_tratamento_do_indesejavel("ddf", ["gás"]) is None
    assert motivo_sem_tratamento_do_indesejavel("bcc", []) is None
    assert motivo_sem_tratamento_do_indesejavel("bcc", ["gás"]) is not None
    assert motivo_sem_tratamento_do_indesejavel("ccr", ["gás"]) is not None


def test_o_resumo_separa_as_fracamente_eficientes():
    """
    A contagem separa as fracas desde 05/10/2026. No agrupamento 2, a inputs,
    as filiais 039, 044 e 048 saem da contagem de eficientes e vão para a de
    fracamente eficientes; a outputs não há nenhuma.
    """
    a_inputs = rodar(CASOS["varejo_grupo2"], "inputs")
    resumo = a_inputs.resumo()
    assert set(resumo["quais_fracamente_eficientes"]) == {39, 44, 48}
    assert resumo["fracamente_eficientes"] == 3
    assert resumo["fortemente_eficientes"] == len(
        fortemente_eficientes(a_inputs, "Filial")
    )
    assert resumo["eficientes"] == (
        resumo["fortemente_eficientes"] + resumo["fracamente_eficientes"]
    )

    a_outputs = rodar(CASOS["varejo_grupo2"], "outputs")
    assert a_outputs.resumo()["fracamente_eficientes"] == 0


def test_a_situacao_diz_fracamente_eficiente():
    """
    Desde 05/10/2026 a coluna "situacao" acompanha a contagem: as três filiais
    com folga no agrupamento 2, a inputs, saem como "fracamente eficiente", e
    continuam verdadeiras na coluna "eficiente", porque estão na fronteira.
    """
    indices = rodar(CASOS["varejo_grupo2"], "inputs").indices.set_index("Filial")
    fracas = indices[indices["situacao"] == "fracamente eficiente"]
    assert set(fracas.index) == {39, 44, 48}
    assert fracas["eficiente"].all()
