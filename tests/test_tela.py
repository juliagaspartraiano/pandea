r"""
test_tela.py: a tela dirigida por um programa, nos três modelos

Este arquivo faz parte das FERRAMENTAS DE TRABALHO, e não do sistema.
Lugar definitivo dele no projeto: tests/test_tela.py

O que ele confere, em uma frase: o que a pessoa escolhe na página de dados
chega ao motor do jeito que ela escolheu, e o número que volta é o mesmo que o
motor daria chamado direto.

Por que ele existe. Os outros testes conferem o motor. Nenhum confere a fiação
da tela: se um dia a página parar de montar a configuração direito, ou passar a
mandar a coluna errada para o lado errado, o motor continua certo e o número na
tela sai errado, sem nenhum teste reprovar. Até aqui, quem pegava isso era um
roteiro rodado à mão, fora do repositório, em 16/09 e nas T3 e T6 da quinzena
5. Este arquivo é esse roteiro guardado, e entrou na T1 da quinzena 6.

Como ele dirige a tela. O Streamlit traz o `AppTest`, que roda uma página sem
navegador: o teste põe a planilha no estado da sessão, escolhe o papel de cada
coluna, clica nos cartões e no botão Calcular, e lê o que a página mostrou.

**O cuidado conhecido:** o `AppTest` não atravessa a navegação entre páginas.
Por isso a página de dados e a de resultados rodam em separado: o resultado
calculado na primeira é posto no estado da sessão da segunda. A página de
resultados é conferida por abrir sem erro, e não pela aparência.

O que NÃO está aqui: a conferência dos números contra a fonte publicada. Isso
é dos testes `test_fonte_*.py`. Aqui a referência é o motor chamado direto com
a mesma planilha, e a diferença tem de ser zero.

Como rodar:

    uv run pytest
"""

import io
from pathlib import Path

import pandas as pd
import pytest
from streamlit.testing.v1 import AppTest

from pandea.contrato import ConfiguracaoDEA
from pandea.core import calcular
from pandea.io import ler_dados
from pandea.utils import motivo_do_bloqueio_do_inverso


RAIZ = Path(__file__).resolve().parent.parent
NAVIOS = RAIZ / "data" / "DMUs_Inputs_Outputs.xlsx"
IES = RAIZ / "data" / "ccr_bcc_ies_freitasalves2016.xlsx"

# O tempo de cada rodada da página. O cálculo do CCR nas 69 IES leva alguns
# segundos, e o padrão do AppTest, de 3, não chega.
TEMPO_LIMITE = 180

# A página roda como um programa à parte, e esse programa precisa achar a
# biblioteca e a pasta app/ do mesmo jeito que o streamlit_app.py acha.
PREAMBULO = (
    "import sys\n"
    f"sys.path.insert(0, {str(RAIZ)!r})\n"
    f"sys.path.insert(0, {str(RAIZ / 'src')!r})\n"
)

# As colunas dos navios, na ordem da planilha. "Navio" e "Ano" ficam
# ignoradas, e "DMU" a tela já marca sozinha como identificador.
CUSTO = "Custos operacionais ($)"
PARADA = "Tempo de parada (dias)"
GAS = "Quantidade de gás queimado (mmscf)"
BARRIS = "Quantidade de barris produzidos"

# As colunas das IES.
ENEM = "Nota do Enem dos ingressantes"
DOCENTES = "Docentes"
ENADE = "Nota do Enade dos concluintes"


# ===========================================================================
# Como o teste mexe na tela
# ===========================================================================

def abrir_pagina_de_dados(nome, conteudo):
    """
    A página de dados, com uma planilha já carregada.

    A planilha entra pelo estado da sessão, na mesma chave em que o campo de
    upload a guarda (`carregar.CHAVE_PLANILHA`). É o que acontece depois que
    a pessoa sobe o arquivo.
    """
    pagina = AppTest.from_string(
        PREAMBULO + "from app.dados import pagina_dados\npagina_dados()\n",
        default_timeout=TEMPO_LIMITE,
    )
    pagina.session_state["planilha_em_uso"] = (nome, conteudo)
    pagina.run()
    return pagina


def abrir_resultados(pagina_de_dados):
    """A página de resultados, com o resultado que a página de dados calculou."""
    pagina = AppTest.from_string(
        PREAMBULO + "from app.resultados import pagina_resultados\n"
        "pagina_resultados()\n",
        default_timeout=TEMPO_LIMITE,
    )
    pagina.session_state["resultado_do_calculo"] = resultado(pagina_de_dados)
    pagina.session_state["tabela_do_calculo"] = (
        pagina_de_dados.session_state["tabela_do_calculo"]
    )
    pagina.run()
    return pagina


def marcar(pagina, papeis):
    """Escolhe o papel de cada coluna, como a pessoa faria no seletor."""
    for coluna, papel in papeis.items():
        pagina.selectbox(key=f"papel__{coluna}").set_value(papel)
    pagina.run()


def escolher_modelo(pagina, modelo):
    pagina.button(key=f"escolher_{modelo}").click().run()


def botao_calcular(pagina):
    return next(b for b in pagina.button if b.label == "Calcular")


def calcular_pela_tela(pagina):
    botao_calcular(pagina).click().run()
    assert not pagina.exception, pagina.exception
    return resultado(pagina)


def resultado(pagina):
    return pagina.session_state["resultado_do_calculo"]


def textos(elementos):
    return " ".join(e.value for e in elementos)


def planilha_em_bytes(tabela):
    memoria = io.BytesIO()
    tabela.to_excel(memoria, index=False)
    return memoria.getvalue()


def indices_iguais(da_tela, do_motor, coluna_id):
    """Os índices dos dois resultados, unidade por unidade, sem diferença."""
    tela = da_tela.indices.set_index(coluna_id)["indice_eficiencia"]
    motor = do_motor.indices.set_index(coluna_id)["indice_eficiencia"]
    assert list(tela.index) == list(motor.index)
    assert (tela - motor).abs().max() == 0


# Os navios classificados como no roteiro de 16/09: dois inputs, o gás como
# indesejável e os barris como desejável.
PAPEIS_DOS_NAVIOS = {
    CUSTO: "input",
    PARADA: "input",
    GAS: "indesejavel",
    BARRIS: "desejavel",
}


@pytest.fixture
def navios():
    pagina = abrir_pagina_de_dados(NAVIOS.name, NAVIOS.read_bytes())
    marcar(pagina, PAPEIS_DOS_NAVIOS)
    return pagina


# ===========================================================================
# 1. Os três modelos calculam pela tela, e o número é o do motor
# ===========================================================================

@pytest.mark.parametrize("tipo_retorno", ["VRS", "CRS"])
def test_ddf_pela_tela_igual_ao_motor(navios, tipo_retorno):
    navios.selectbox(key="tipo_de_retorno_ddf").set_value(tipo_retorno).run()
    da_tela = calcular_pela_tela(navios)

    do_motor = calcular(ler_dados(NAVIOS), ConfiguracaoDEA(
        coluna_id="DMU",
        inputs=[CUSTO, PARADA],
        outputs_bons=[BARRIS],
        outputs_indesejaveis=[GAS],
        modelo="ddf",
        tipo_retorno=tipo_retorno,
    ))

    assert len(da_tela.indices) == 23
    indices_iguais(da_tela, do_motor, "DMU")
    assert not abrir_resultados(navios).exception


def test_resultados_da_ddf_trazem_o_aviso_da_referencia_do_1_menos_beta(navios):
    """
    Decisão da Profa. Lidia em 30/10/2026: embaixo da tabela da DDF, junto da
    frase da conversão, o aviso de onde vem o 1−β. A referência é a mesma
    constante que o PDF usa.
    """
    from pandea.ddf import AVISO_DA_EFICIENCIA, REFERENCIA_DA_EFICIENCIA

    calcular_pela_tela(navios)
    pagina = abrir_resultados(navios)
    assert not pagina.exception

    legendas = [c.value for c in pagina.caption]
    assert AVISO_DA_EFICIENCIA in legendas
    assert REFERENCIA_DA_EFICIENCIA in AVISO_DA_EFICIENCIA


def test_bcc_com_tratamento_input_pela_tela(navios):
    escolher_modelo(navios, "bcc")
    navios.selectbox(key="orientacao_bcc").set_value("outputs").run()
    navios.selectbox(key="indesejavel_bcc").set_value("input").run()
    da_tela = calcular_pela_tela(navios)

    config = da_tela.configuracao
    assert (config.modelo, config.tratamento_indesejavel) == ("bcc", "input")
    assert config.outputs_indesejaveis == [GAS]

    # As 8 eficientes da Tabela 11 de Ferreira (2024).
    assert da_tela.quantas_eficientes() == 8

    do_motor = calcular(ler_dados(NAVIOS), ConfiguracaoDEA(
        coluna_id="DMU",
        inputs=[CUSTO, PARADA],
        outputs_bons=[BARRIS],
        outputs_indesejaveis=[GAS],
        modelo="bcc",
        tipo_retorno="VRS",
        orientacao="outputs",
        tratamento_indesejavel="input",
    ))
    indices_iguais(da_tela, do_motor, "DMU")
    assert not abrir_resultados(navios).exception


@pytest.mark.parametrize("orientacao", ["inputs", "outputs"])
def test_ccr_pela_tela(orientacao):
    pagina = abrir_pagina_de_dados(IES.name, IES.read_bytes())
    marcar(pagina, {ENEM: "input", DOCENTES: "input", ENADE: "desejavel"})
    escolher_modelo(pagina, "ccr")

    # O CCR só existe em CRS: o campo vem fixo e desligado.
    tipo = pagina.selectbox(key="tipo_de_retorno_ccr")
    assert (tipo.value, tipo.disabled) == ("CRS", True)

    pagina.selectbox(key="orientacao_ccr").set_value(orientacao).run()
    da_tela = calcular_pela_tela(pagina)

    # As 3 eficientes da Tabela 7 de Freitas Alves (2016).
    assert da_tela.quantas_eficientes() == 3

    do_motor = calcular(ler_dados(IES), ConfiguracaoDEA(
        coluna_id="DMU",
        inputs=[ENEM, DOCENTES],
        outputs_bons=[ENADE],
        modelo="ccr",
        tipo_retorno="CRS",
        orientacao=orientacao,
    ))
    indices_iguais(da_tela, do_motor, "DMU")
    assert not abrir_resultados(pagina).exception


# ===========================================================================
# 2. As recusas que a tela faz antes de calcular
# ===========================================================================

def test_radial_sem_tratamento_fica_pendente(navios):
    escolher_modelo(navios, "bcc")

    assert navios.selectbox(key="indesejavel_bcc").value is None
    assert botao_calcular(navios).disabled
    assert "Falta isto antes de calcular" in textos(navios.warning)


def test_inverso_com_zero_e_recusado_e_input_calcula():
    tabela = pd.read_excel(NAVIOS)
    tabela.loc[0, GAS] = 0
    pagina = abrir_pagina_de_dados("navios_com_zero.xlsx", planilha_em_bytes(tabela))
    marcar(pagina, PAPEIS_DOS_NAVIOS)
    escolher_modelo(pagina, "bcc")

    pagina.selectbox(key="indesejavel_bcc").set_value("inverso").run()
    assert botao_calcular(pagina).disabled
    assert motivo_do_bloqueio_do_inverso("bcc", [GAS]) in textos(pagina.error)

    pagina.selectbox(key="indesejavel_bcc").set_value("input").run()
    assert not botao_calcular(pagina).disabled
    assert not pagina.error


def test_pendencia_de_texto_diz_onde_esta():
    """
    T4 da quinzena 6: a pendência aponta as células, pelo que está escrito e
    pela DMU, em vez de só contar quantas são.
    """
    tabela = pd.read_excel(NAVIOS)
    tabela[CUSTO] = tabela[CUSTO].astype(object)
    tabela.loc[2, CUSTO] = "n/d"
    pagina = abrir_pagina_de_dados("navios_com_texto.xlsx", planilha_em_bytes(tabela))
    marcar(pagina, PAPEIS_DOS_NAVIOS)

    aviso = textos(pagina.warning)
    assert f"`n/d` na DMU `{tabela.loc[2, 'DMU']}`" in aviso
    assert "marque esta coluna como **Ignorada**" in aviso


def test_pendencia_de_input_diz_o_que_marcar():
    pagina = abrir_pagina_de_dados(NAVIOS.name, NAVIOS.read_bytes())
    marcar(pagina, {BARRIS: "desejavel"})

    assert "Marque como **Input** pelo menos uma coluna" in textos(pagina.warning)


def test_ccr_bloqueado_com_coluna_negativa():
    tabela = pd.read_excel(NAVIOS)
    tabela.loc[0, PARADA] = -5
    pagina = abrir_pagina_de_dados("navios_com_negativo.xlsx", planilha_em_bytes(tabela))
    marcar(pagina, PAPEIS_DOS_NAVIOS)

    cartao = pagina.button(key="escolher_ccr")
    assert (cartao.label, cartao.disabled) == ("Bloqueado", True)
    assert "CCR está bloqueado para esta tabela" in textos(pagina.info)


def test_bcc_nao_se_orienta_ao_lado_transladado():
    """
    A regra da Profa. Lidia de 27/10/2026, pela tela.

    Com o tempo de parada negativo, o input é transladado. Orientado a inputs,
    o BCC fica pendente, com a frase da biblioteca; orientado a outputs, o
    botão liga.
    """
    tabela = pd.read_excel(NAVIOS)
    tabela.loc[0, PARADA] = -5
    pagina = abrir_pagina_de_dados("navios_com_negativo.xlsx", planilha_em_bytes(tabela))
    marcar(pagina, PAPEIS_DOS_NAVIOS)
    escolher_modelo(pagina, "bcc")
    pagina.selectbox(key="indesejavel_bcc").set_value("input").run()

    pagina.selectbox(key="orientacao_bcc").set_value("inputs").run()
    assert botao_calcular(pagina).disabled
    assert "O BCC não pode ser orientado a inputs" in textos(pagina.warning)

    pagina.selectbox(key="orientacao_bcc").set_value("outputs").run()
    assert not botao_calcular(pagina).disabled
    assert "não pode ser orientado" not in textos(pagina.warning)


# ===========================================================================
# 3. Trocar de modelo não desarruma o que já estava escolhido
# ===========================================================================

def test_ir_ao_bcc_e_voltar_a_ddf(navios):
    """
    O defeito corrigido em 25/09/2026: quem ia a outro modelo e voltava para
    a DDF encontrava a orientação vazia, e o cálculo não saía.
    """
    antes = list(navios.session_state["orientacao_por_variavel"])
    assert antes

    escolher_modelo(navios, "bcc")
    escolher_modelo(navios, "ddf")

    assert list(navios.session_state["orientacao_por_variavel"]) == antes
    assert not botao_calcular(navios).disabled


# ===========================================================================
# 4. A troca para a DDF com um clique (T5 da quinzena 6)
# ===========================================================================

def test_usar_a_ddf_troca_o_modelo_e_mantem_as_colunas(navios):
    """
    A segunda metade da regra de 21/08/2026: o aviso de que a DDF é a
    formulação adequada para o indesejável vem com o botão que faz a troca.
    """
    escolher_modelo(navios, "bcc")
    navios.selectbox(key="indesejavel_bcc").set_value("input").run()

    navios.button(key="trocar_para_ddf").click().run()

    assert navios.session_state["escolha_do_modelo"] == "ddf"
    for coluna, papel in PAPEIS_DOS_NAVIOS.items():
        assert navios.selectbox(key=f"papel__{coluna}").value == papel
    assert not botao_calcular(navios).disabled

    da_tela = calcular_pela_tela(navios)
    assert da_tela.configuracao.modelo == "ddf"
    assert da_tela.configuracao.tratamento_indesejavel is None

    # De volta ao BCC, o tratamento não está mais marcado: precisa ser
    # escolhido de novo, como da primeira vez.
    escolher_modelo(navios, "bcc")
    assert navios.selectbox(key="indesejavel_bcc").value is None


def test_resultados_tem_o_botao_para_o_relatorio(navios):
    """A pedido de Julia em 22/10/2026: o fim dos resultados leva ao relatório."""
    calcular_pela_tela(navios)
    pagina = abrir_resultados(navios)

    botao = pagina.button(key="ir_relatorio_resultados")
    assert botao.label == "Montar o relatório"


def test_resultados_mostra_as_folgas_do_conjunto_como_o_pdf(navios):
    """
    A pedido de Julia em 09/11/2026: a seção do PDF "Quanto ainda dá para
    melhorar pelas folgas" também na tela, com os mesmos números.
    """
    from pandea.relatorio import melhorias_pelas_folgas

    calcular_pela_tela(navios)
    pagina = abrir_resultados(navios)
    assert not pagina.exception

    titulos = [s.value for s in pagina.subheader]
    assert "Quanto ainda dá para melhorar pelas folgas" in titulos

    esperado = melhorias_pelas_folgas(
        resultado(navios), navios.session_state["tabela_do_calculo"]
    )
    tabelas = [t.value for t in pagina.dataframe]
    folga_por_unidade = next(t for t in tabelas if "sobra" in t and "unidade" in t)
    assert len(folga_por_unidade) == len(esperado)
    assert list(folga_por_unidade["quanto"]) == [m["pct"] for m in esperado]
