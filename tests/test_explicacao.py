r"""
test_explicacao.py: as frases para quem não conhece DEA

Este arquivo faz parte das FERRAMENTAS DE TRABALHO, e não do sistema.
Lugar definitivo dele no projeto: tests/test_explicacao.py

O que ele confere: que a frase de cada unidade diz a coisa certa em cada
modelo e orientação. É a parte delicada da versão do relatório "para quem não
conhece DEA" (22/10/2026): a mesma distância se diz de um jeito na DDF, de
outro no radial a outputs e de outro no radial a inputs, e quem lê não tem
como perceber se a frase estiver errada.

Os números esperados vêm dos resultados que os outros testes já conferem
contra a fonte; aqui se confere a tradução deles em palavras. A unidade G dos
navios é a mais longe da fronteira nos três modelos, e por isso é a usada.

Como rodar:

    uv run pytest
"""

from pathlib import Path

import pytest

from pandea import explicacao
from pandea.contrato import ConfiguracaoDEA
from pandea.core import calcular
from pandea.io import ler_dados

from test_fonte_bcc import CASOS


RAIZ = Path(__file__).resolve().parent.parent
NAVIOS = RAIZ / "data" / "DMUs_Inputs_Outputs.xlsx"

CUSTO = "Custos operacionais ($)"
PARADA = "Tempo de parada (dias)"
GAS = "Quantidade de gás queimado (mmscf)"
BARRIS = "Quantidade de barris produzidos"


@pytest.fixture(scope="module")
def tabela():
    return ler_dados(NAVIOS)


def rodar(tabela, modelo="ddf", tipo_retorno="VRS", orientacao="simultanea",
          tratamento=None):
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


def indice(resultado, unidade):
    return resultado.indices.set_index("DMU").loc[unidade, "indice_eficiencia"]


# ===========================================================================
# 1. A frase de abertura, que é a que muda com o modelo
# ===========================================================================

def test_ddf_fala_em_melhorar_as_variaveis_orientadas(tabela):
    resultado = rodar(tabela)
    frase = explicacao.frase_da_unidade(resultado, "G", tabela)

    assert round(indice(resultado, "G"), 2) == 0.45
    assert frase.startswith(
        f"Poderia aumentar {BARRIS} e reduzir {GAS} em cerca de 45% do que tem hoje"
    )


def test_radial_a_outputs_fala_em_produzir_mais(tabela):
    resultado = rodar(tabela, "bcc", "VRS", "outputs", "input")
    frase = explicacao.frase_da_unidade(resultado, "G", tabela)

    # índice 0,5224: produz 52% do que poderia, e 1/0,5224 - 1 = 91% a mais.
    assert frase.startswith(
        "Produz cerca de 52% do que poderia: sem usar mais recursos, poderia "
        "produzir cerca de 91% a mais."
    )


def test_radial_a_inputs_fala_em_usar_menos(tabela):
    resultado = rodar(tabela, "ccr", "CRS", "inputs", "input")
    frase = explicacao.frase_da_unidade(resultado, "G", tabela)

    # índice 0,4718: 1 - 0,4718 = 53% menos recursos.
    assert frase.startswith(
        "Poderia obter os mesmos resultados com cerca de 53% menos recursos."
    )


# ===========================================================================
# 2. Os números das frases são os da planilha e os do alvo
# ===========================================================================

def test_o_que_mudar_vem_do_alvo(tabela):
    resultado = rodar(tabela)
    frase = explicacao.frase_da_unidade(resultado, "G", tabela)

    assert f"{BARRIS} de 2.022,31 para 2.939,57" in frase
    assert f"{GAS} de 178,96 para 97,79" in frase
    # Custo não muda na projeção da G, e por isso não aparece.
    assert CUSTO not in frase.split("Para chegar à fronteira:")[1]


def test_sem_planilha_a_frase_fica_so_na_abertura(tabela):
    resultado = rodar(tabela)
    frase = explicacao.frase_da_unidade(resultado, "G")

    assert "Para chegar à fronteira" not in frase


# ===========================================================================
# 3. Quem está na fronteira
# ===========================================================================

def test_eficiente_diz_para_quantas_serve_de_exemplo(tabela):
    resultado = rodar(tabela)
    n = explicacao.quantas_tem_como_referencia(resultado, "A")

    assert n > 0
    assert explicacao.frase_da_unidade(resultado, "A", tabela) == (
        f"Está na fronteira e serve de exemplo para {n} outras unidades."
    )
    assert explicacao.referencias(resultado, "A") == []


def test_fracamente_eficiente_diz_o_que_ajustar():
    """As filiais 039, 044 e 048 do varejo, agrupamento 2, a inputs."""
    caso = CASOS["varejo_grupo2"]
    dados = ler_dados(RAIZ / "data" / caso["base"])
    resultado = calcular(dados, ConfiguracaoDEA(
        coluna_id="Filial", inputs=caso["inputs"], outputs_bons=caso["outputs"],
        modelo="bcc", tipo_retorno="VRS", orientacao="inputs",
    ))
    frase = explicacao.frase_da_unidade(resultado, "039", dados)

    assert frase.startswith("Está na fronteira, mas ainda tem um ponto a ajustar: ")


def test_referencias_sao_as_de_maior_peso(tabela):
    resultado = rodar(tabela)
    exemplos = explicacao.referencias(resultado, "G")

    pesos = resultado.benchmarks[resultado.benchmarks["DMU"] == "G"]
    pesos = pesos.set_index("referencia")["lambda"]
    assert exemplos == list(pesos.sort_values(ascending=False).index[:3])


# ===========================================================================
# 4. Os textos gerais
# ===========================================================================

def test_resumo_simples(tabela):
    assert explicacao.resumo_simples(rodar(tabela)) == (
        "Das 23 unidades, 8 estão na fronteira, isto é, são as melhores da "
        "amostra; e 15 podem melhorar."
    )


@pytest.mark.parametrize("tratamento, trecho", [
    (None, "entrou no próprio cálculo"),
    ("input", "foi tratado como um recurso a economizar"),
    ("inverso", "entrou invertido"),
])
def test_os_cuidados_dizem_o_tratamento(tabela, tratamento, trecho):
    modelo = "ddf" if tratamento is None else "bcc"
    orientacao = "simultanea" if tratamento is None else "outputs"
    resultado = rodar(tabela, modelo, "VRS", orientacao, tratamento)

    assert any(trecho in c for c in explicacao.cuidados(resultado))


def test_sobre_os_dados_diz_o_papel_de_cada_coluna(tabela):
    texto = explicacao.sobre_os_dados(rodar(tabela), "navios.csv")

    assert texto.startswith("23 unidades avaliadas (coluna 'DMU'), da planilha navios.csv.")
    assert f"Recursos consumidos (inputs): {CUSTO} e {PARADA}." in texto
    assert f"Resultados indesejáveis, que se quer reduzir: {GAS}." in texto
