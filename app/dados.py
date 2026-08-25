"""
dados.py — a página 2, onde o problema de DEA é definido
========================================================

Reúne, em ordem, as três partes que definem um cálculo:

    carregar.py     a planilha entra e é mostrada como foi lida
    classificar.py  cada coluna ganha um papel
    conferir.py     a classificação vira uma configuração, ou diz o que falta

Este arquivo só encadeia as três. Toda a lógica está nelas.

A escolha do modelo e do tipo de retorno entra aqui na quinzena 2, junto com
o cálculo. Por ora a configuração é montada com a DDF, que é o modelo que já
existe.
"""

import streamlit as st

from app import estilo
from app.carregar import secao_planilha
from app.classificar import secao_classificacao
from app.conferir import secao_conferencia


def pagina_dados():
    """Monta a página "Dados e modelo"."""
    estilo.olho("Página 2")
    st.title("Dados e modelo")
    st.markdown(
        "Carregue a planilha, confira a leitura, diga o que é cada coluna e "
        "escolha o modelo. Tudo o que define o cálculo fica nesta tela."
    )
    st.divider()

    tabela = secao_planilha()

    # Enquanto não há planilha, o resto da página não faz sentido: não há
    # coluna para classificar nem modelo para escolher.
    if tabela is None:
        return

    st.divider()
    classificacao = secao_classificacao(tabela)

    st.divider()
    secao_conferencia(tabela, classificacao)
