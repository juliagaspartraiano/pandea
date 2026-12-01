r"""
test_relatorio.py: o relatório em PDF, nos três modelos

Este arquivo faz parte das FERRAMENTAS DE TRABALHO, e não do sistema.
Lugar definitivo dele no projeto: tests/test_relatorio.py

O que ele confere: que o PDF sai nos três modelos, que o que a pessoa escreveu
e o tratamento do indesejável com os seus problemas entram nele, que as
caixas da página tiram as seções desmarcadas, e que a página de relatório
monta sem erro com um resultado. Entrou na T7 da quinzena 6.

**Como o teste lê o PDF.** O PDF guarda o texto comprimido. Para procurar uma
frase, o teste gera o documento sem compressão, trocando a classe da página
por uma que desliga a compressão. O documento é o mesmo; só o arquivo fica
maior. Assim não é preciso uma biblioteca a mais só para ler PDF.

A aparência não é conferida aqui: foi vista com os olhos, página por página,
em 22/10/2026.

Como rodar:

    uv run pytest
"""

from pathlib import Path

import pytest
from streamlit.testing.v1 import AppTest

import pandea.relatorio as relatorio
from pandea.contrato import ConfiguracaoDEA
from pandea.core import calcular
from pandea.io import ler_dados
from pandea.ddf import AVISO_DA_EFICIENCIA, REFERENCIA_DA_EFICIENCIA
from pandea.relatorio import relatorio_em_pdf

from test_tela import PREAMBULO, TEMPO_LIMITE


RAIZ = Path(__file__).resolve().parent.parent
NAVIOS = RAIZ / "data" / "DMUs_Inputs_Outputs.xlsx"

CUSTO = "Custos operacionais ($)"
PARADA = "Tempo de parada (dias)"
GAS = "Quantidade de gás queimado (mmscf)"
BARRIS = "Quantidade de barris produzidos"

PROBLEMA_DE_EXEMPLO = "Um problema declarado de exemplo (Scheel, 2001)."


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


@pytest.fixture
def sem_compressao(monkeypatch):
    """Faz o relatório sair sem compressão, para o texto ser procurável."""
    class Aberto(relatorio._Documento):
        def __init__(self, *args, **kwargs):
            super().__init__(*args, **kwargs)
            self.set_compression(False)

    monkeypatch.setattr(relatorio, "_Documento", Aberto)


def _texto_do_pdf(pdf):
    """
    O texto do PDF, lido como um leitor de PDF leria.

    Desde 09/11/2026 o relatório embute a Liberation Sans, e com fonte embutida
    o texto vai para o arquivo como números de desenho de letra, não como as
    letras. Procurar a frase nos bytes, como antes, deixou de funcionar.
    """
    from io import BytesIO

    from pypdf import PdfReader

    paginas = PdfReader(BytesIO(pdf)).pages
    return " ".join(" ".join(p.extract_text().split()) for p in paginas)


def tem(pdf, frase):
    return " ".join(frase.split()) in _texto_do_pdf(pdf)


CASOS = [
    ("ddf", "VRS", "simultanea", None),
    ("bcc", "VRS", "outputs", "input"),
    ("ccr", "CRS", "inputs", "inverso"),
]


@pytest.mark.parametrize("modelo, tipo_retorno, orientacao, tratamento", CASOS)
def test_o_pdf_sai_nos_tres_modelos(tabela, modelo, tipo_retorno, orientacao, tratamento):
    resultado = rodar(tabela, modelo, tipo_retorno, orientacao, tratamento)
    pdf = relatorio_em_pdf(resultado, leitura="Uma leitura.", dados=tabela,
                           incluir={"dados": True})

    assert pdf.startswith(b"%PDF")
    assert len(pdf) > 5000


def test_a_leitura_e_o_tratamento_entram(tabela, sem_compressao):
    resultado = rodar(tabela, "bcc", "VRS", "outputs", "inverso")
    pdf = relatorio_em_pdf(
        resultado,
        leitura="As unidades da fronteira concentram-se em 2021.",
        problemas_do_tratamento=[PROBLEMA_DE_EXEMPLO],
    )

    assert tem(pdf, "As unidades da fronteira concentram-se em 2021.")
    assert tem(pdf, "output indesejável transformado em 1/b")
    # O PDF escreve os parênteses com uma barra antes, então a busca vai até eles.
    assert tem(pdf, "Um problema declarado de exemplo")


def test_sem_leitura_a_secao_diz_que_nao_foi_escrita(tabela, sem_compressao):
    pdf = relatorio_em_pdf(rodar(tabela, "ddf", "VRS"))

    assert tem(pdf, "Nenhuma leitura foi escrita.")


def test_as_caixas_tiram_as_secoes(tabela, sem_compressao):
    resultado = rodar(tabela, "ddf", "VRS")
    tudo = relatorio_em_pdf(resultado)
    pouco = relatorio_em_pdf(
        resultado, incluir={"grafico": False, "detalhe": False, "validacao": False}
    )

    assert tem(tudo, "Benchmarks") and not tem(pouco, "Benchmarks")
    assert tem(tudo, "Validação") and not tem(pouco, "Validação")
    assert tem(pouco, "Leitura dos resultados")


def test_o_que_a_fonte_nao_escreve_e_trocado(tabela):
    """
    Aspas curvas, travessão e letra grega saem como são, desde a troca para a
    Liberation Sans em 09/11/2026; o emoji, que nem ela escreve, vira "?" e
    não derruba o PDF.
    """
    resultado = rodar(tabela, "ddf", "VRS")
    pdf = relatorio_em_pdf(resultado, leitura="“Beta” — β ≥ 0 🙂")

    assert pdf.startswith(b"%PDF")
    assert relatorio._texto("“Beta” — β ≥ 0 🙂") == "“Beta” — β ≥ 0 ?"
    assert tem(pdf, "β ≥ 0")


def test_a_pagina_de_relatorio_monta_com_um_resultado(tabela):
    pagina = AppTest.from_string(
        PREAMBULO + "from app.relatorio import pagina_relatorio\npagina_relatorio()\n",
        default_timeout=TEMPO_LIMITE,
    )
    pagina.session_state["resultado_do_calculo"] = rodar(tabela, "bcc", "VRS", "outputs", "input")
    pagina.session_state["tabela_do_calculo"] = tabela
    pagina.run()
    assert not pagina.exception

    pagina.text_area(key="leitura_do_relatorio").set_value("Minha leitura.").run()
    pagina.checkbox(key="rel_grafico").uncheck().run()
    assert not pagina.exception
    assert pagina.session_state["leitura_do_relatorio__guardado"] == "Minha leitura."


def test_a_pagina_sem_resultado_leva_aos_dados():
    pagina = AppTest.from_string(
        PREAMBULO + "from app.relatorio import pagina_relatorio\npagina_relatorio()\n",
        default_timeout=TEMPO_LIMITE,
    )
    pagina.run()
    assert not pagina.exception
    assert any(b.label == "Ir para Dados e modelo" for b in pagina.button)


def test_as_eficientes_da_ddf_aparecem_no_grafico(tabela, sem_compressao):
    """
    Na DDF, quem está na fronteira tem beta 0 e não tem barra. Desde 22/10/2026
    o gráfico da tela põe um losango na cor da situação e escreve a situação
    ao lado do 0.0%, e o do PDF põe um quadradinho e escreve ao lado do número.
    """
    import pandas as pd
    from pandea.viz import COR_EFICIENTE, plotar_betas

    resultado = rodar(tabela, "ddf", "VRS")
    indices = resultado.indices
    figura = plotar_betas(pd.DataFrame({
        "DMU": indices["DMU"], "beta": indices["indice_eficiencia"],
        "situacao": indices["situacao"],
    }))

    losangos = [t for t in figura.data if t.type == "scatter"]
    assert len(losangos) == 1
    assert sorted(losangos[0].x) == ["A", "D", "E", "I", "R", "S", "T", "W"]
    assert set(losangos[0].marker.color) == {COR_EFICIENTE}

    verdes = next(t for t in figura.data if t.type == "bar" and t.name == "Eficiente")
    assert all("0.0%" in r and "eficiente" in r for r in verdes.text)

    pdf = relatorio_em_pdf(resultado)
    assert tem(pdf, "0,0000  eficiente")


# ===========================================================================
# A versão para quem não conhece DEA, e o cabeçalho (22/10/2026)
# ===========================================================================

def test_o_cabecalho_traz_titulo_e_sobre_os_dados(tabela, sem_compressao):
    pdf = relatorio_em_pdf(
        rodar(tabela, "ddf", "VRS"),
        titulo="Eficiência dos navios-plataforma",
        descricao_dos_dados="Seis navios acompanhados em quatro anos.",
        nome_da_planilha="navios.csv",
    )

    assert tem(pdf, "Eficiência dos navios-plataforma")
    assert tem(pdf, "Seis navios acompanhados em quatro anos.")
    assert tem(pdf, "23 unidades avaliadas")
    assert tem(pdf, "da planilha navios.csv")


def test_sem_titulo_fica_o_padrao(tabela, sem_compressao):
    pdf = relatorio_em_pdf(rodar(tabela, "ddf", "VRS"), titulo="   ")

    assert tem(pdf, "Relatório de eficiência")


def test_a_versao_para_quem_nao_conhece_explica_e_poe_o_tecnico_no_anexo(
        tabela, sem_compressao):
    resultado = rodar(tabela, "bcc", "VRS", "outputs", "input")
    simples = relatorio_em_pdf(resultado, publico="leigo", dados=tabela)
    tecnico = relatorio_em_pdf(resultado, publico="tecnico", dados=tabela)

    for secao in ("O que esta análise faz", "Unidade por unidade",
                  "Como ler com cuidado", "Anexo técnico"):
        assert tem(simples, secao) and not tem(tecnico, secao)
    assert tem(simples, "Produz cerca de 52% do que poderia")
    # As tabelas técnicas continuam, no anexo.
    assert tem(simples, "Benchmarks")


def test_sem_item_tecnico_marcado_nao_ha_anexo(tabela, sem_compressao):
    resultado = rodar(tabela, "ddf", "VRS")
    pdf = relatorio_em_pdf(resultado, publico="leigo", incluir={
        "configuracao": False, "indices": False, "detalhe": False, "dados": False,
    })

    assert not tem(pdf, "Anexo técnico")
    assert tem(pdf, "Como ler com cuidado")


def test_publico_desconhecido_e_recusado(tabela):
    with pytest.raises(ValueError, match="Não conheço o público"):
        relatorio_em_pdf(rodar(tabela, "ddf", "VRS"), publico="gestor")


def test_a_pagina_oferece_os_dois_publicos(tabela):
    pagina = AppTest.from_string(
        PREAMBULO + "from app.relatorio import pagina_relatorio\npagina_relatorio()\n",
        default_timeout=TEMPO_LIMITE,
    )
    pagina.session_state["resultado_do_calculo"] = rodar(tabela, "ddf", "VRS")
    pagina.session_state["tabela_do_calculo"] = tabela
    pagina.run()

    escolha = pagina.radio(key="rel_publico")
    assert escolha.value == "tecnico"
    escolha.set_value("leigo").run()
    pagina.text_input(key="rel_titulo").set_value("Navios").run()
    assert not pagina.exception
    assert "**Navios**" in [m.value for m in pagina.markdown]


def test_o_botao_poe_o_rascunho_no_campo(tabela):
    pagina = AppTest.from_string(
        PREAMBULO + "from app.relatorio import pagina_relatorio\npagina_relatorio()\n",
        default_timeout=TEMPO_LIMITE,
    )
    pagina.session_state["resultado_do_calculo"] = rodar(tabela, "ddf", "VRS")
    pagina.session_state["tabela_do_calculo"] = tabela
    pagina.run()

    botao = pagina.button(key="sugerir_rascunho")
    assert botao.label == "Sugerir um rascunho"
    botao.click().run()

    texto = pagina.text_area(key="leitura_do_relatorio").value
    assert texto.startswith("Por Ano, as unidades na fronteira")
    assert pagina.button(key="sugerir_rascunho").label == "Trocar pelo rascunho"


def test_a_tabela_da_ddf_traz_a_eficiencia(tabela, sem_compressao):
    """
    T5 da quinzena 7: a tela mostra o beta e a eficiência lado a lado desde
    23/10/2026, e o PDF só trazia o beta. Agora traz os dois, com a mesma
    frase da conversão. Nos radiais, nada muda.
    """
    ddf = relatorio_em_pdf(rodar(tabela, "ddf", "VRS"))
    bcc = relatorio_em_pdf(rodar(tabela, "bcc", "VRS", "outputs", "input"))

    assert tem(ddf, "Eficiência")
    assert tem(ddf, "A eficiência sai do Beta (β)")
    assert not tem(bcc, "A eficiência sai do Beta (β)")
    # O β e o sinal de menos da frase saem como são.
    assert "?" not in relatorio._texto(relatorio.CONVERSAO_DA_EFICIENCIA)
    # Pedido da Profa. Lidia em 09/11/2026: a letra grega ao lado do beta e
    # a conta da eficiência no cabeçalho, com o β.
    assert tem(ddf, "Eficiência = (1−β)/(1+β)")
    # Julia, 09/11/2026: o cabeçalho é "Beta (β)", com a palavra e a letra.
    assert tem(ddf, "Beta (β)")


def test_o_modelo_vem_em_destaque_e_os_alvos_antes_das_folgas(tabela, sem_compressao):
    """Pedidos da Profa. Lidia em 09/11/2026, no relatório técnico."""
    resultado = rodar(tabela, "ddf", "VRS")
    pdf = relatorio_em_pdf(resultado, dados=tabela)
    texto = _texto_do_pdf(pdf)

    assert "MODELO USADO" in texto
    assert texto.index("MODELO USADO") < texto.index("Sobre os dados")
    assert texto.index("Alvos") < texto.index("Folgas")
    assert texto.index("Folgas") < texto.index("Quanto ainda dá para melhorar pelas folgas")
    assert "Onde estão as folgas" in texto
    assert "pode reduzir" in texto

    # Sem a planilha não há observado, e a seção das barras não entra.
    sem_dados = _texto_do_pdf(relatorio_em_pdf(resultado))
    assert "Quanto ainda dá para melhorar" not in sem_dados


def test_o_pdf_da_ddf_traz_o_aviso_da_referencia_do_1_menos_beta(tabela, sem_compressao):
    """
    Decisão da Profa. Lidia em 30/10/2026: a eficiência da DDF que só reduz o
    output indesejável fica 1−β, com um aviso citando de onde a conta vem.
    O aviso sai embaixo da tabela da DDF, e não nos radiais.
    """
    ddf = relatorio_em_pdf(rodar(tabela, "ddf", "VRS"))
    bcc = relatorio_em_pdf(rodar(tabela, "bcc", "VRS", "outputs", "input"))

    assert tem(ddf, REFERENCIA_DA_EFICIENCIA)
    assert tem(ddf, "Com a direção só no output indesejável")
    assert not tem(bcc, REFERENCIA_DA_EFICIENCIA)
    # O β e o sinal de menos do aviso saem como são.
    assert "?" not in relatorio._texto(AVISO_DA_EFICIENCIA)
