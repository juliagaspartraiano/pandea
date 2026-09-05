"""
principal.py — a moldura da tela e a navegação
==============================================

Este arquivo não lê planilha, não classifica coluna e não calcula. Ele monta
a moldura (configuração da página, estilo, barra lateral) e diz quais páginas
existem. O conteúdo de cada uma está no seu próprio arquivo.

As quatro páginas são as do mockup aprovado em 21/08/2026. Duas existem de
verdade; as outras duas estão na tela dizendo o que falta para elas, e não
escondidas, porque quem abre a ferramenta precisa ver para onde ela vai.

    1 · Início            app/inicio.py       feito
    2 · Dados e modelo    app/dados.py        feito
    3 · Resultados        app/resultados.py   feito
    4 · Relatório         aqui, provisória    quinzena 6

Fora dessa numeração, em seção própria da barra lateral, fica a página
"Saiba mais" (`app/sobre.py`): o que é o projeto e como ele está andando.
Ela não é passo de uso nenhum, e por isso não entra como página 5.

Estado do trabalho: quinzena 1 fechada, e a quinzena 2 ligou a tela ao cálculo
da DDF. O relatório entra na quinzena 6.
"""

import streamlit as st

from pandea import __version__ as versao_biblioteca

from app import calculo, estilo, navegacao
from app.carregar import CHAVE_PLANILHA
from app.dados import pagina_dados
from app.inicio import pagina_inicio
from app.relatorio import pagina_relatorio
from app.resultados import pagina_resultados
from app.sobre import pagina_sobre


# ===========================================================================
# Moldura
# ===========================================================================

def _configurar_pagina():
    """Define título da aba do navegador, ícone e largura da página."""
    st.set_page_config(
        page_title="PANDEA",
        page_icon="📐",
        layout="wide",
        initial_sidebar_state="expanded",
    )


def _barra_lateral():
    """
    A coluna da esquerda: assinatura, estado e filiação.

    A navegação entra entre a assinatura e o estado, e quem a desenha é o
    próprio Streamlit, a partir da lista de páginas. Por isso a assinatura é
    escrita antes de `st.navigation` e o resto, depois.
    """
    with st.sidebar:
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
                f"{resumo['eficientes']} na fronteira"
            )

        st.divider()
        estilo.rodape_lateral()
        st.caption(f"Biblioteca de cálculo: versão {versao_biblioteca}")


# ===========================================================================
# A tela
# ===========================================================================

def montar_tela():
    """Monta a tela inteira. É a única função que o `streamlit_app.py` chama."""
    _configurar_pagina()
    estilo.aplicar()

    # A assinatura vem antes da navegação, para ficar acima dela.
    with st.sidebar:
        estilo.assinatura()

    pagina_de_dados = st.Page(
        pagina_dados, title="Dados e modelo", icon=":material/table_chart:",
        url_path="dados",
    )

    pagina_de_resultados = st.Page(
        pagina_resultados, title="Resultados",
        icon=":material/insights:", url_path="resultados",
    )

    def ir_para_dados():
        """Leva para a página de dados."""
        st.switch_page(pagina_de_dados)

    def ir_para_resultados():
        """Leva para a página de resultados."""
        st.switch_page(pagina_de_resultados)

    # Deixa as funções disponíveis para qualquer página que precise delas, sem
    # que nenhuma precise conhecer a lista de páginas.
    navegacao.registrar_ida_para_dados(ir_para_dados)
    navegacao.registrar_ida_para_resultados(ir_para_resultados)

    pagina_de_sobre = st.Page(
        pagina_sobre, title="Sobre o projeto",
        icon=":material/info:", url_path="sobre",
    )

    # A página inicial precisa poder levar para lá a partir da tarja de aviso.
    navegacao.registrar_pagina_sobre(pagina_de_sobre)

    # A barra lateral sai em duas seções, e não numa lista corrida. As quatro
    # primeiras páginas são os passos de uma análise, em ordem; "Saiba mais"
    # não é passo nenhum. Numa lista só, ela apareceria como um quinto passo,
    # e quem chegasse de fora leria o fluxo errado.
    paginas = {
        "A ferramenta": [
            st.Page(
                pagina_inicio,
                title="Início",
                icon=":material/home:",
                default=True,
                url_path="inicio",
            ),
            pagina_de_dados,
            pagina_de_resultados,
            st.Page(
                pagina_relatorio, title="Relatório",
                icon=":material/description:", url_path="relatorio",
            ),
        ],
        "Saiba mais": [pagina_de_sobre],
    }

    menu = st.navigation(paginas)

    # O resto da barra lateral vem depois, para ficar abaixo da navegação.
    _barra_lateral()

    menu.run()
