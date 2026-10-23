r"""
test_leitura.py: a leitura tolerante a planilhas de terceiros

Este arquivo faz parte das FERRAMENTAS DE TRABALHO, e não do sistema.
Lugar definitivo dele no projeto: tests/test_leitura.py

O que ele confere: que o `ler_dados` lê sozinho as planilhas que chegam de
outras pessoas do jeito que elas costumam chegar, e diz o que ajustou. Os
casos vêm da seção 5.1 do plano da quinzena 1 (o teste com planilha real de
24/08/2026) e da anotação de 24/09/2026 sobre o "001" das filiais do varejo.
Entrou na T3 da quinzena 6.

| Caso | O que acontecia antes |
|---|---|
| cabeçalho mesclado em duas linhas | uma linha fantasma vazia punha buraco em toda coluna |
| coluna formatada e sem valor | aparecia como coluna "Unnamed" |
| CSV do Excel em português | uma coluna só, ou erro em inglês sobre bytes |
| código "001" | virava o número 1 |
| arquivo .xls | erro do pandas, em inglês, pedindo o xlrd |
| arquivo que não abre | erro do pandas, em inglês |

As planilhas são montadas dentro do próprio teste, pequenas, para cada caso
mostrar só a coisa que ele confere.

Como rodar:

    uv run pytest
"""

import io
from pathlib import Path

import openpyxl
import pandas as pd
import pytest

from pandea.io import ler_dados, listar_abas

from test_tela import abrir_pagina_de_dados, textos


RAIZ = Path(__file__).resolve().parent.parent


def arquivo(nome, conteudo):
    """Um arquivo em memória, como o que a tela entrega."""
    memoria = io.BytesIO(conteudo)
    memoria.name = nome
    return memoria


def excel(linhas, mesclar=()):
    """Os bytes de um .xlsx com estas linhas, a primeira sendo o cabeçalho."""
    pasta = openpyxl.Workbook()
    aba = pasta.active
    for linha in linhas:
        aba.append(linha)
    for intervalo in mesclar:
        aba.merge_cells(intervalo)
    memoria = io.BytesIO()
    pasta.save(memoria)
    return memoria.getvalue()


# ===========================================================================
# 1. O que a planilha traz além dos dados
# ===========================================================================

def test_cabecalho_mesclado_nao_deixa_linha_fantasma():
    conteudo = excel(
        [["Unidade", "Custo", "Produção"], [None, None, None], ["A", 10, 5], ["B", 12, 7]],
        mesclar=["A1:A2", "B1:B2", "C1:C2"],
    )
    tabela = ler_dados(arquivo("mesclado.xlsx", conteudo))

    assert list(tabela["Unidade"]) == ["A", "B"]
    assert pd.api.types.is_integer_dtype(tabela["Custo"])
    assert tabela.attrs["leitura"] == [
        "Descartei 1 linha inteiramente vazia (linha 2 da planilha)."
    ]


def test_o_numero_da_linha_descartada_conta_as_linhas_puladas():
    conteudo = excel(
        [["Relatório de 2026"], ["Unidade", "Custo"], [None, None], ["A", 10]]
    )
    tabela = ler_dados(arquivo("titulo.xlsx", conteudo), linhas_a_pular=1)

    assert len(tabela) == 1
    assert "linha 3 da planilha" in tabela.attrs["leitura"][0]


def test_coluna_sem_valor_e_descartada():
    conteudo = excel([["Unidade", "Custo", "Observação"], ["A", 10, None], ["B", 12, None]])
    tabela = ler_dados(arquivo("coluna_vazia.xlsx", conteudo))

    assert list(tabela.columns) == ["Unidade", "Custo"]
    assert tabela.attrs["leitura"] == ["Descartei 1 coluna sem nenhum valor: 'Observação'."]


def test_linha_com_um_buraco_nao_e_descartada():
    """Só sai a linha que não tem NADA. Um buraco é dado faltando, e a tela avisa."""
    conteudo = excel([["Unidade", "Custo"], ["A", 10], ["B", None]])
    tabela = ler_dados(arquivo("buraco.xlsx", conteudo))

    assert len(tabela) == 2
    assert tabela.attrs["leitura"] == []


# ===========================================================================
# 2. O CSV do Excel em português
# ===========================================================================

def test_csv_com_ponto_e_virgula_virgula_decimal_e_codificacao_do_windows():
    texto = "Unidade;Custo (R$);Produção\nA;1.234,5;3,5\nB;980;4\n"
    tabela = ler_dados(arquivo("brasil.csv", texto.encode("cp1252")))

    assert list(tabela.columns) == ["Unidade", "Custo (R$)", "Produção"]
    assert list(tabela["Custo (R$)"]) == [1234.5, 980.0]
    assert list(tabela["Produção"]) == [3.5, 4.0]
    assert len(tabela.attrs["leitura"]) == 2
    assert "codificação do Excel no Windows" in tabela.attrs["leitura"][0]
    assert "ponto e vírgula" in tabela.attrs["leitura"][1]


def test_csv_com_virgula_continua_como_era():
    texto = "Unidade,Custo,Produção\nA,10.5,3\nB,12,4\n"
    tabela = ler_dados(arquivo("simples.csv", texto.encode("utf-8")))

    assert list(tabela["Custo"]) == [10.5, 12.0]
    assert pd.api.types.is_integer_dtype(tabela["Produção"])
    assert tabela.attrs["leitura"] == []


def test_csv_vazio_diz_o_que_fazer():
    with pytest.raises(ValueError, match="está vazio"):
        ler_dados(arquivo("vazio.csv", b""))


def test_coluna_com_palavra_continua_texto():
    """Basta uma célula de texto para a coluna não virar número: a tela aponta a célula."""
    texto = "Unidade;Custo\nA;10\nB;n/d\n"
    tabela = ler_dados(arquivo("palavra.csv", texto.encode("utf-8")))

    assert list(tabela["Custo"]) == ["10", "n/d"]


# ===========================================================================
# 3. O código com zero à esquerda
# ===========================================================================

def test_codigo_com_zero_a_esquerda_fica_texto_no_csv():
    texto = "Filial,Custo\n001,10\n002,12\n"
    tabela = ler_dados(arquivo("filiais.csv", texto.encode("utf-8")))

    assert list(tabela["Filial"]) == ["001", "002"]
    assert pd.api.types.is_integer_dtype(tabela["Custo"])
    assert "zero à esquerda (ex.: 001)" in tabela.attrs["leitura"][0]


def test_as_filiais_do_varejo_chegam_com_o_zero():
    """A anotação de 24/09/2026: no Excel do varejo, a célula de texto "001" virava 1."""
    tabela = ler_dados(RAIZ / "data" / "bcc_varejo_saboia2020.xlsx")

    assert tabela["Filial"].iloc[0] == "001"


def test_numero_guardado_como_texto_no_excel_vira_numero():
    """Célula de texto com "22" ou "3,5" é número para quem digitou, e continua sendo."""
    conteudo = excel([["Unidade", "Custo", "Nota"], ["A", "22", "3,5"], ["B", 30, "4"]])
    tabela = ler_dados(arquivo("texto.xlsx", conteudo))

    assert list(tabela["Custo"]) == [22, 30]
    assert list(tabela["Nota"]) == [3.5, 4.0]


# ===========================================================================
# 4. O arquivo que não abre
# ===========================================================================

def test_xls_pede_para_salvar_como_xlsx():
    for funcao in (ler_dados, listar_abas):
        with pytest.raises(ValueError, match="Salvar como"):
            funcao(arquivo("antigo.xls", b"qualquer coisa"))


def test_arquivo_que_nao_e_excel_tem_frase_em_portugues():
    for funcao in (ler_dados, listar_abas):
        with pytest.raises(ValueError, match="Não consegui ler 'falso.xlsx' como Excel"):
            funcao(arquivo("falso.xlsx", "isto não é uma planilha".encode("utf-8")))


# ===========================================================================
# 5. A tela diz o que foi ajustado
# ===========================================================================

def test_a_tela_mostra_os_ajustes():
    texto = "DMU;Custo;Produção\nA;10,5;3\nB;12;4\nC;9;5\n"
    pagina = abrir_pagina_de_dados("brasil.csv", texto.encode("utf-8"))

    assert not pagina.exception
    assert "Ajustei a leitura" in textos(pagina.info)
    assert "ponto e vírgula" in textos(pagina.info)
