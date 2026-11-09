"""
A página "Referências" (sugestão da Profa. Lidia em 09/11/2026).

Confere que ela abre sem erro e que toda obra citada na página de dados está
na lista. Sem a segunda conferência, uma citação nova na tela poderia ficar
de fora da página sem ninguém notar.
"""

import re

from streamlit.testing.v1 import AppTest

from app.conferir import PROBLEMAS_DO_TRATAMENTO
from app.referencias import CAMINHO_DAS_REFERENCIAS


def _pagina():
    from app.referencias import pagina_referencias
    pagina_referencias()


def test_a_pagina_abre_e_mostra_as_tres_secoes():
    tela = AppTest.from_function(_pagina).run()
    assert not tela.exception
    texto = "\n".join(m.value for m in tela.markdown)
    for secao in ("Os modelos", "O output indesejável", "Os casos de conferência"):
        assert secao in texto


def test_toda_obra_citada_na_tela_esta_na_lista():
    lista = CAMINHO_DAS_REFERENCIAS.read_text(encoding="utf-8").upper()
    for problemas in PROBLEMAS_DO_TRATAMENTO.values():
        for frase in problemas:
            for citacao in re.findall(r"\(([^()]*\d{4})\)", frase):
                primeiro_autor = citacao.split()[0].strip(",").upper()
                ano = citacao[-4:]
                assert primeiro_autor in lista, citacao
                assert ano in lista, citacao
