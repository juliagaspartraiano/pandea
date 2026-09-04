"""
navegacao.py — como uma página leva para outra
===============================================

Várias páginas precisam de um botão que leve para outra: a inicial, Resultados
e Relatório levam para "Dados e modelo", e a página de dados, depois de
calcular, leva para Resultados. Nenhuma delas deveria precisar conhecer a lista
de páginas para isso.

Este arquivo resolve com um registro simples: quem monta a navegação
(`principal.py`) deixa aqui as funções que trocam de página, e quem precisa
delas pede pelo nome do destino, sem saber como foram construídas.

Sem isso, cada página teria de receber a função por parâmetro, e a assinatura
de cada uma passaria a depender da estrutura de navegação, que é justamente o
que se quer evitar.
"""

import streamlit as st


# Preenchido por principal.py ao montar a navegação: {destino: função}.
_destinos = {}


def registrar(destino, funcao):
    """Guarda a função que leva para um destino."""
    _destinos[destino] = funcao


def ir_para(destino):
    """Leva para o destino, se ele já tiver sido registrado."""
    funcao = _destinos.get(destino)
    if funcao is not None:
        funcao()


def botao(destino, rotulo, tipo="primary", chave=None):
    """
    Um botão que leva para um destino.

    Está aqui, e não repetido em cada página, para que todas digam a mesma
    coisa: quem vê o mesmo botão em lugares diferentes espera o mesmo destino.
    """
    if st.button(rotulo, type=tipo, key=chave):
        ir_para(destino)


# ===========================================================================
# Os destinos que existem hoje
# ===========================================================================
# Cada destino ganha um par de funções com nome próprio, em vez de as páginas
# saírem escrevendo o texto "dados" e "resultados" por conta. Errar o nome de
# um destino é o tipo de engano que não dá erro nenhum: o botão simplesmente
# não faz nada, e ninguém descobre por quê.

def registrar_ida_para_dados(funcao):
    """Guarda a função que leva para a página de dados."""
    registrar("dados", funcao)


def ir_para_dados():
    """Leva para a página de dados."""
    ir_para("dados")


def botao_ir_para_dados(rotulo="Ir para Dados e modelo", tipo="primary", chave=None):
    """O botão que leva para a página de dados."""
    botao("dados", rotulo, tipo, chave)


def registrar_ida_para_resultados(funcao):
    """Guarda a função que leva para a página de resultados."""
    registrar("resultados", funcao)


def ir_para_resultados():
    """Leva para a página de resultados."""
    ir_para("resultados")


def botao_ir_para_resultados(rotulo="Ver os resultados", tipo="primary", chave=None):
    """O botão que leva para a página de resultados."""
    botao("resultados", rotulo, tipo, chave)
