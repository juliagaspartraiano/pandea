"""
navegacao.py — como uma página leva para outra
===============================================

Três páginas precisam de um botão que leve para "Dados e modelo": a inicial,
Resultados e Relatório. Todas as três chegam ao mesmo lugar, e nenhuma delas
deveria precisar conhecer a lista de páginas para isso.

Este arquivo resolve com um registro simples: quem monta a navegação
(`principal.py`) deixa aqui a função que troca de página, e quem precisa dela
pede sem saber como foi construída.

Sem isso, cada página teria de receber a função por parâmetro, e a assinatura
de cada uma passaria a depender da estrutura de navegação, que é justamente o
que se quer evitar.
"""

import streamlit as st


# Preenchido por principal.py ao montar a navegação.
_ir_para_dados = None


def registrar_ida_para_dados(funcao):
    """Guarda a função que leva para a página de dados."""
    global _ir_para_dados
    _ir_para_dados = funcao


def ir_para_dados():
    """Leva para a página de dados."""
    if _ir_para_dados is not None:
        _ir_para_dados()


def botao_ir_para_dados(rotulo="Ir para Dados e modelo", tipo="primary", chave=None):
    """
    O botão que leva para a página de dados.

    Está aqui, e não repetido em cada página, para que as três digam a mesma
    coisa: quem vê o mesmo botão em lugares diferentes espera o mesmo destino.
    """
    if st.button(rotulo, type=tipo, key=chave):
        ir_para_dados()
