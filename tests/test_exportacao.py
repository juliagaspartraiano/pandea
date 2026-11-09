r"""
test_exportacao.py: o arquivo exportado diz como o resultado foi calculado

Este arquivo faz parte das FERRAMENTAS DE TRABALHO, e não do sistema.
Lugar definitivo dele no projeto: tests/test_exportacao.py

O que ele confere: que o Excel e o CSV que a página de resultados oferece, nos
três modelos, saem com a configuração que produziu os números, e que o nome
do arquivo distingue dois cálculos diferentes. É a regra de 21/08/2026: o
tratamento do output indesejável viaja com o resultado, na tela, na
exportação e no relatório. Entrou na T6 da quinzena 6, quando o CSV passou a
levar a configuração.

Os arquivos são relidos pelo pandas, que é o que um programa faria com eles
depois.

Como rodar:

    uv run pytest
"""

import io
from pathlib import Path

import pandas as pd
import pytest

from pandea.contrato import ConfiguracaoDEA
from pandea.core import calcular
from pandea.io import ler_dados, nome_de_arquivo, resultado_em_csv, resultado_em_excel


RAIZ = Path(__file__).resolve().parent.parent
NAVIOS = RAIZ / "data" / "DMUs_Inputs_Outputs.xlsx"

CUSTO = "Custos operacionais ($)"
PARADA = "Tempo de parada (dias)"
GAS = "Quantidade de gás queimado (mmscf)"
BARRIS = "Quantidade de barris produzidos"


@pytest.fixture(scope="module")
def tabela():
    return ler_dados(NAVIOS)


def rodar(tabela, modelo, tipo_retorno, orientacao="simultanea", tratamento=None):
    return calcular(tabela, ConfiguracaoDEA(
        coluna_id="DMU",
        inputs=[CUSTO, PARADA],
        outputs_bons=[BARRIS],
        outputs_indesejaveis=[GAS],
        modelo=modelo,
        tipo_retorno=tipo_retorno,
        orientacao=orientacao,
        tratamento_indesejavel=tratamento,
    ))


# Um cálculo de cada modelo, com o nome de arquivo e a linha de configuração
# que o CSV deve trazer.
CASOS = [
    (("ddf", "VRS"), "pandea_ddf_VRS",
     ("ddf", "VRS", f"{BARRIS};{GAS}", "nenhum")),
    (("bcc", "VRS", "outputs", "input"), "pandea_bcc_VRS_outputs_input",
     ("bcc", "VRS", "outputs", "input")),
    (("bcc", "VRS", "outputs", "inverso"), "pandea_bcc_VRS_outputs_inverso",
     ("bcc", "VRS", "outputs", "inverso")),
    (("ccr", "CRS", "inputs", "input"), "pandea_ccr_CRS_inputs_input",
     ("ccr", "CRS", "inputs", "input")),
]


@pytest.mark.parametrize("argumentos, nome, configuracao", CASOS)
def test_o_csv_traz_a_configuracao_em_cada_linha(tabela, argumentos, nome, configuracao):
    resultado = rodar(tabela, *argumentos)
    lido = pd.read_csv(io.BytesIO(resultado_em_csv(resultado)), encoding="utf-8-sig")

    colunas = ["modelo", "tipo_retorno", "orientacao", "tratamento_indesejavel"]
    assert list(lido.columns[:4]) == colunas
    assert len(lido) == 23
    for coluna, esperado in zip(colunas, configuracao):
        assert set(lido[coluna]) == {esperado}

    # Os índices continuam os mesmos, na mesma ordem da tela.
    ordenados = resultado.indices_ordenados()
    assert list(lido["DMU"]) == list(ordenados["DMU"])
    assert (lido["indice_eficiencia"] - ordenados["indice_eficiencia"].values).abs().max() < 1e-12


@pytest.mark.parametrize("argumentos, nome, configuracao", CASOS)
def test_o_nome_do_arquivo_distingue_os_calculos(tabela, argumentos, nome, configuracao):
    resultado = rodar(tabela, *argumentos)

    assert nome_de_arquivo(resultado, "csv") == f"{nome}.csv"
    assert nome_de_arquivo(resultado, "xlsx") == f"{nome}.xlsx"


def test_o_excel_traz_o_tratamento_na_aba_de_configuracao(tabela):
    resultado = rodar(tabela, "bcc", "VRS", "outputs", "inverso")
    abas = pd.read_excel(io.BytesIO(resultado_em_excel(resultado)), sheet_name=None)

    assert list(abas) == ["configuracao", "indices", "folgas", "alvos", "benchmarks"]
    configuracao = dict(zip(abas["configuracao"]["Item"], abas["configuracao"]["Valor"]))
    assert configuracao["Tratamento do indesejável"].startswith(
        "output indesejável transformado em 1/b"
    )


def test_o_excel_sai_formatado(tabela):
    """
    09/11/2026: o Excel sai com a formatação que Julia definiu numa planilha
    formatada à mão. Cabeçalho em negrito e cinza escuro, primeira coluna em
    cinza claro, tudo centralizado e com borda, colunas largas o bastante.
    """
    import openpyxl

    resultado = rodar(tabela, "bcc", "VRS", "outputs", "inverso")
    pasta = openpyxl.load_workbook(io.BytesIO(resultado_em_excel(resultado)))

    for aba in pasta.worksheets:
        topo = aba["A1"]
        assert topo.font.bold
        assert topo.fill.fgColor.rgb.endswith("AEAAAA")
        assert aba["A2"].fill.fgColor.rgb.endswith("D0CECE")
        assert aba["B2"].fill.fill_type is None
        for linha in aba.iter_rows():
            for celula in linha:
                assert celula.alignment.horizontal == "center"
                assert celula.border.bottom.style == "thin"
        for coluna in aba.columns:
            textos = [c.value for c in coluna if isinstance(c.value, str)]
            if textos:
                largura = aba.column_dimensions[coluna[0].column_letter].width
                assert largura >= min(max(len(t) for t in textos), 100)


def test_os_benchmarks_do_excel_ficam_numa_linha_por_dmu(tabela):
    """
    09/11/2026, pedido da Profa. Lidia: no Excel, cada DMU numa linha só, com
    as referências e os lambdas lado a lado, do maior lambda para o menor.
    Os pares têm de ser os mesmos da tabela longa.
    """
    resultado = rodar(tabela, "bcc", "VRS", "outputs", "inverso")
    larga = pd.read_excel(
        io.BytesIO(resultado_em_excel(resultado)), sheet_name="benchmarks"
    )
    longa = resultado.benchmarks

    assert larga["DMU"].is_unique
    assert list(larga["DMU"]) == list(dict.fromkeys(longa["DMU"]))
    assert list(larga.columns[1:3]) == ["Referência 1", "λ 1"]

    n = (len(larga.columns) - 1) // 2
    for _, linha in larga.iterrows():
        refs = [linha[f"Referência {i}"] for i in range(1, n + 1)
                if pd.notna(linha[f"Referência {i}"])]
        lams = [linha[f"λ {i}"] for i in range(1, n + 1)
                if pd.notna(linha[f"λ {i}"])]
        assert lams == sorted(lams, reverse=True)
        dela = longa[longa["DMU"] == linha["DMU"]]
        assert dict(zip(refs, lams)) == pytest.approx(
            dict(zip(dela["referencia"], dela["lambda"]))
        )


def test_o_nome_da_ddf_diz_quando_a_direcao_nao_e_a_padrao(tabela):
    """
    T5 da quinzena 7: a DDF de direção padrão e a de direção só no gás saíam
    com o mesmo nome, e uma sobrescrevia a outra na pasta de downloads.
    """
    def ddf(direcao):
        return calcular(tabela, ConfiguracaoDEA(
            coluna_id="DMU",
            inputs=[CUSTO, PARADA],
            outputs_bons=[BARRIS],
            outputs_indesejaveis=[GAS],
            modelo="ddf",
            tipo_retorno="VRS",
            variaveis_orientadas=direcao,
        ))

    # A direção padrão escrita à mão é a padrão: o nome não muda.
    assert nome_de_arquivo(ddf([BARRIS, GAS]), "xlsx") == "pandea_ddf_VRS.xlsx"
    assert nome_de_arquivo(ddf([GAS]), "xlsx") == "pandea_ddf_VRS_direcao_indesejaveis.xlsx"
    assert (
        nome_de_arquivo(ddf([CUSTO, BARRIS]), "csv")
        == "pandea_ddf_VRS_direcao_inputs_desejaveis.csv"
    )
