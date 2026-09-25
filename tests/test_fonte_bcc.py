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


def rodar(caso):
    tabela = limpar_nomes_colunas(ler_dados(RAIZ / "data" / caso["base"]))
    config = ConfiguracaoDEA(
        coluna_id=caso["coluna_id"],
        inputs=caso["inputs"],
        outputs_bons=caso["outputs"],
        outputs_indesejaveis=[],
        modelo="bcc",
        tipo_retorno="VRS",
        orientacao="outputs",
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


def test_bcc_orientado_a_inputs_ainda_e_recusado():
    """Até a T4, o pedido sai com mensagem, e não com número inventado."""
    dados = CASOS["ies"]
    tabela = limpar_nomes_colunas(ler_dados(RAIZ / "data" / dados["base"]))
    config = ConfiguracaoDEA(
        coluna_id=dados["coluna_id"], inputs=dados["inputs"],
        outputs_bons=dados["outputs"], outputs_indesejaveis=[],
        modelo="bcc", tipo_retorno="VRS", orientacao="inputs",
    )
    with pytest.raises(NotImplementedError, match="inputs"):
        calcular(tabela, config)
