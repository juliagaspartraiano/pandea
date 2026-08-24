"""
principal.py — a montagem da tela do PANDEA
===========================================

Este arquivo monta a página que o usuário vê. Ele não lê planilha e não
calcula: chama, na ordem, as seções que fazem cada coisa, e cuida da moldura
(título, barra lateral, estado geral).

Estado do trabalho (quinzena 1 do cronograma da IC):

    T1  moldura da tela e ligação com a biblioteca .......... feito
    T2  motor aceitando arquivo vindo do navegador .......... feito
    T3  contrato de entrada e saída do cálculo ............. feito
    T4  carregar a planilha e mostrar a tabela lida ........ feito
    T5  dizer o que é cada coluna ......................... feito
    T6  validação e memória da sessão ..................... feito

O cálculo em si só entra na quinzena 2. O botão "Calcular" já aparece na tela,
desligado, para deixar visível onde ele vai encaixar.
"""

import streamlit as st

from pandea import __version__ as versao_biblioteca

from app.carregar import secao_planilha
from app.classificar import secao_classificacao
from app.conferir import secao_conferencia


# ===========================================================================
# Moldura da página
# ===========================================================================

def _configurar_pagina():
    """Define título da aba do navegador, ícone e largura da página."""
    st.set_page_config(
        page_title="PANDEA",
        page_icon="📊",
        layout="wide",
        initial_sidebar_state="expanded",
    )


def _barra_lateral(tabela):
    """
    Monta a coluna da esquerda: identificação e estado da sessão.

    Os dois indicadores de estado vêm do mockup aprovado em 21/08. Eles
    respondem, a qualquer momento, à pergunta "em que pé está o meu trabalho",
    sem a pessoa precisar rolar a página para descobrir.
    """
    with st.sidebar:
        st.markdown("### PANDEA")
        st.caption("Plataforma Aberta de Análise DEA")
        st.divider()

        st.markdown("**Estado**")

        if tabela is None:
            st.markdown("○ Sem planilha carregada")
        else:
            st.markdown(
                f"● {len(tabela)} linhas e {len(tabela.columns)} colunas lidas"
            )

        # O cálculo é a quinzena 2, então este indicador ainda é sempre o
        # mesmo. Está certo assim: nada foi calculado porque nada calcula.
        st.markdown("○ Sem cálculo")

        st.divider()
        st.caption(f"Biblioteca de cálculo: versão {versao_biblioteca}")


# ===========================================================================
# A tela
# ===========================================================================

def montar_tela():
    """
    Monta a tela inteira. É a única função que o `streamlit_app.py` chama.
    """
    _configurar_pagina()

    st.title("Dados e modelo")
    st.markdown(
        "Carregue a planilha, confira a leitura, diga o que é cada coluna e "
        "escolha o modelo. Tudo o que define o cálculo fica nesta tela."
    )
    st.divider()

    # --- T4: a planilha entra ----------------------------------------------
    tabela = secao_planilha()

    # A barra lateral é montada depois da seção acima porque precisa saber se
    # há tabela. No Streamlit a ordem de montagem não é a ordem na tela: o que
    # vai para `st.sidebar` aparece à esquerda, seja qual for o momento em que
    # foi criado.
    _barra_lateral(tabela)

    # Enquanto não há planilha, o resto da tela não faz sentido: não há coluna
    # para classificar nem modelo para escolher. Paramos aqui.
    if tabela is None:
        return

    st.divider()

    # --- T5: cada coluna ganha um papel -------------------------------------
    classificacao = secao_classificacao(tabela)

    st.divider()

    # --- T6: a classificação vira um problema de DEA, ou diz o que falta ----
    # A escolha do modelo e do tipo de retorno entra aqui na quinzena 2, junto
    # com o cálculo. Por ora a configuração é montada com a DDF, que é o
    # modelo que já existe.
    secao_conferencia(tabela, classificacao)
