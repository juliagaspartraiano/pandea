"""
dados.py — a página 2, onde o problema de DEA é definido
========================================================

Reúne, em ordem, as quatro partes que definem e disparam um cálculo:

    carregar.py     a planilha entra e é mostrada como foi lida
    classificar.py  cada coluna ganha um papel
    conferir.py     a classificação e o modelo viram uma configuração, ou a
                    tela diz o que ainda falta
    calculo.py      o botão que roda, e o resultado que fica guardado

Este arquivo só encadeia as quatro. Toda a lógica está nelas.

A ordem é a do mockup e não é arbitrária: cada seção só faz sentido depois da
anterior, e por isso a página termina onde o problema parar de estar completo.
"""

import streamlit as st

from app import estilo
from app.calculo import secao_calculo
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
    config = secao_conferencia(tabela, classificacao)

    st.divider()
    secao_calculo(tabela, config)
