"""
principal.py — a moldura da tela e a navegação
==============================================

Este arquivo não lê planilha, não classifica coluna e não calcula. Ele monta
a moldura (configuração da página, estilo, barra lateral) e diz quais páginas
existem. O conteúdo de cada uma está no seu próprio arquivo.

As quatro páginas são as do mockup aprovado em 21/08/2026, e as quatro existem
de verdade desde a T7 da quinzena 6 (22/10/2026), quando o relatório passou a
gerar o PDF.

    1 · Início            app/inicio.py       feito
    2 · Dados e modelo    app/dados.py        feito
    3 · Resultados        app/resultados.py   feito
    4 · Relatório         app/relatorio.py    feito

Fora dessa numeração, em seção própria da barra lateral ("Saiba mais"), ficam
"Sobre o projeto" (`app/sobre.py`), o que é o projeto e como ele está andando,
"Referências" (`app/referencias.py`), as obras que a ferramenta cita, e "Como
usar" (`app/como_usar.py`), o roteiro da planilha ao resultado. Nenhuma das três
é passo de uso, e por isso não entram como páginas 5, 6 e 7.
"""

from pathlib import Path

import streamlit as st

from pandea import __version__ as versao_biblioteca

from app import calculo, estilo, navegacao
from app.carregar import CHAVE_PLANILHA
from app.como_usar import pagina_como_usar
from app.dados import pagina_dados
from app.inicio import pagina_inicio
from app.relatorio import pagina_relatorio
from app.resultados import pagina_resultados
from app.referencias import pagina_referencias
from app.sobre import pagina_sobre


# ===========================================================================
# Moldura
# ===========================================================================

def _configurar_pagina():
    """
    Define título da aba do navegador, ícone e largura da página.

    O ícone é a marca, e não mais o emoji de esquadro. Vai o arquivo de 180
    px, e não o de 16: o Streamlit aceita uma imagem só, e em tela de alta
    densidade a aba pede 32 px de verdade, que o navegador tira melhor de uma
    imagem grande. O de 16, desenhado à parte, continua na pasta para quem
    precisar dele.

    Se o arquivo sumir, volta o emoji. Uma tela que não abre por causa de um
    desenho seria pior que uma aba com o ícone errado.
    """
    icone = Path(__file__).resolve().parent / "marca" / "pandea-180.png"
    st.set_page_config(
        page_title="PANDEA",
        page_icon=str(icone) if icone.exists() else "📐",
        layout="wide",
        initial_sidebar_state="expanded",
    )


def _barra_lateral(paginas):
    """
    A coluna da esquerda inteira, na ordem: assinatura, menu, caixa de
    sugestões, estado, filiação.

    **Por que o menu é desenhado aqui, e não pelo Streamlit.** O widget de
    navegação dele fica sempre no topo da barra lateral, venha ele antes ou
    depois no código, e não há como pôr nada acima. O único lugar acima é o
    `st.logo`, que tem 32px de altura: cabe o bicho e o nome, e não cabe a
    sigla por extenso, que sairia com 4px e ainda viraria imagem.

    Como a assinatura tem que ficar em cima, e inteira, a navegação passou a
    ser nossa. `st.navigation` continua fazendo o trabalho dele, que é rotear e
    dizer qual página roda; só o desenho da lista é que mudou de mão, e ele sai
    de `st.page_link`, que marca sozinho a página atual.
    """
    with st.sidebar:
        estilo.assinatura()

        for secao, lista in paginas.items():
            if secao:  # seção sem nome não ganha rótulo
                estilo.olho(secao)
            for pagina in lista:
                st.page_link(pagina, use_container_width=True)

        # Logo abaixo de "Referências", o último item do menu.
        estilo.sugestoes_lateral()

        st.divider()
        estilo.olho("Estado")

        planilha = st.session_state.get(CHAVE_PLANILHA)
        if planilha is None:
            st.markdown("○ Sem planilha carregada")
        else:
            st.markdown(f"● Planilha carregada: {planilha[0]}")

        resultado = calculo.resultado_atual()
        if resultado is None:
            st.markdown("○ Sem cálculo")
        else:
            resumo = resultado.resumo()
            st.markdown(
                f"● Calculado: {resumo['dmus']} unidades, "
                f"{resumo['fortemente_eficientes']} eficientes"
                + (f", {resumo['fracamente_eficientes']} fracamente"
                   if resumo["fracamente_eficientes"] else "")
            )

        st.divider()
        estilo.rodape_lateral()
        st.caption(f"Biblioteca de cálculo: versão {versao_biblioteca}")


# ===========================================================================
# Os campos que sobrevivem à troca de página
# ===========================================================================

# Os começos das chaves dos campos que precisam guardar a escolha quando a
# pessoa vai a outra página e volta. O Streamlit apaga o valor de um campo que
# deixa de ser desenhado, e trocar de página tira da tela todos os campos da
# página anterior. Até 17/12/2026, quem classificava as colunas, ia olhar os
# Resultados e voltava a Dados e modelo encontrava todas as colunas como
# "Ignorada", e o tipo de retorno e o tratamento do indesejável de volta ao
# padrão.
#
# Ficam de fora os campos que já guardam uma cópia própria (a orientação da
# DDF, em conferir.py, e os do Relatório, em relatorio._lembrar), os campos
# desligados de valor fixo (`indesejavel_fixo_`), e os botões, cujo valor o
# Streamlit não deixa gravar.
CAMPOS_QUE_SOBREVIVEM = (
    "papel__",            # o papel de cada coluna (classificar.py)
    "tipo_de_retorno_",   # VRS ou CRS, um por modelo (conferir.py)
    "orientacao_bcc",     # a orientação dos modelos radiais (conferir.py)
    "orientacao_ccr",
    "indesejavel_bcc",    # o tratamento do indesejável (conferir.py)
    "indesejavel_ccr",
    "dmu_em_detalhe",     # a unidade aberta no detalhe (resultados.py)
)


def _segurar_campos():
    """
    Regrava o valor de cada campo da lista, no começo de cada execução.

    É a solução que a documentação do Streamlit dá para isso ("Widget
    behavior", reter o estado ao trocar de página): uma chave gravada pelo
    código na execução corrente não entra na limpeza dos campos que sumiram.
    Este arquivo roda em toda execução, qualquer que seja a página, e por isso
    a regravação mora aqui e não em cada página.
    """
    for chave in list(st.session_state.keys()):
        if chave.startswith(CAMPOS_QUE_SOBREVIVEM):
            st.session_state[chave] = st.session_state[chave]


# ===========================================================================
# A tela
# ===========================================================================

def montar_tela():
    """Monta a tela inteira. É a única função que o `streamlit_app.py` chama."""
    _configurar_pagina()
    estilo.aplicar()
    _segurar_campos()

    pagina_de_dados = st.Page(
        pagina_dados, title="Dados e modelo", icon=":material/table_chart:",
        url_path="dados",
    )

    pagina_de_resultados = st.Page(
        pagina_resultados, title="Resultados",
        icon=":material/insights:", url_path="resultados",
    )

    pagina_de_relatorio = st.Page(
        pagina_relatorio, title="Relatório",
        icon=":material/description:", url_path="relatorio",
    )

    def ir_para_dados():
        """Leva para a página de dados."""
        st.switch_page(pagina_de_dados)

    def ir_para_resultados():
        """Leva para a página de resultados."""
        st.switch_page(pagina_de_resultados)

    def ir_para_relatorio():
        """Leva para a página de relatório."""
        st.switch_page(pagina_de_relatorio)

    # Deixa as funções disponíveis para qualquer página que precise delas, sem
    # que nenhuma precise conhecer a lista de páginas.
    navegacao.registrar_ida_para_dados(ir_para_dados)
    navegacao.registrar_ida_para_resultados(ir_para_resultados)
    navegacao.registrar_ida_para_relatorio(ir_para_relatorio)

    pagina_de_sobre = st.Page(
        pagina_sobre, title="Sobre o projeto",
        icon=":material/info:", url_path="sobre",
    )

    # A página inicial precisa poder levar para lá a partir da tarja de aviso.
    navegacao.registrar_pagina_sobre(pagina_de_sobre)

    pagina_de_como_usar = st.Page(
        pagina_como_usar, title="Como usar",
        icon=":material/route:", url_path="como-usar",
    )

    # A página inicial leva para lá, logo abaixo dos três passos.
    navegacao.registrar_pagina_como_usar(pagina_de_como_usar)

    pagina_de_referencias = st.Page(
        pagina_referencias, title="Referências",
        icon=":material/menu_book:", url_path="referencias",
    )

    # A barra lateral sai em duas seções, e não numa lista corrida. As quatro
    # primeiras páginas são os passos de uma análise, em ordem; "Saiba mais"
    # não é passo nenhum. Numa lista só, ela apareceria como um quinto passo,
    # e quem chegasse de fora leria o fluxo errado.
    #
    # A primeira seção não tem título, e isso é o desenho, não esquecimento:
    # o que separa "Saiba mais" do resto é ele ter um rótulo e o resto não.
    # Escrever "A ferramenta" em cima dos quatro passos era nomear o óbvio, e
    # ainda empurrava o primeiro passo para baixo.
    paginas = {
        "": [
            st.Page(
                pagina_inicio,
                title="Início",
                icon=":material/home:",
                default=True,
                url_path="inicio",
            ),
            pagina_de_dados,
            pagina_de_resultados,
            pagina_de_relatorio,
        ],
        "Saiba mais": [pagina_de_como_usar, pagina_de_sobre, pagina_de_referencias],
    }

    # O widget do Streamlit fica escondido, e não a navegação: `st.navigation`
    # continua roteando e dizendo qual página roda. Só a lista de links mudou
    # de mão, e o motivo está em `_barra_lateral`.
    menu = st.navigation(paginas, position="hidden")

    _barra_lateral(paginas)

    menu.run()
