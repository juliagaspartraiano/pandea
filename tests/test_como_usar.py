"""
A página "Como usar" (T1 da quinzena 8, decisão de Julia em 09/11/2026).

Confere três coisas:

1. A página abre sem erro e mostra os cinco passos.
2. Os lugares de captura não aparecem como texto. Sem a imagem, o comentário
   tem de sumir; se vazasse, a pessoa leria "<!-- CAPTURA 1 -->" na tela.
3. Todo nome em negrito no roteiro existe no código da tela. O roteiro manda
   clicar em botões pelo nome; se um botão mudar de nome e o roteiro não, a
   pessoa procura um botão que não existe. Este teste é o que avisa.
"""

import re
from pathlib import Path

from streamlit.testing.v1 import AppTest

from app.como_usar import CAMINHO_DO_ROTEIRO, pedacos_do_roteiro


RAIZ = Path(__file__).resolve().parent.parent

PASSOS = (
    "1. Abrir os dados",
    "2. Dizer o que é cada coluna",
    "3. Escolher o modelo",
    "4. Calcular e ler o resultado",
    "5. Baixar o resultado",
)


def _pagina():
    from app.como_usar import pagina_como_usar
    pagina_como_usar()


def test_a_pagina_abre_e_mostra_os_cinco_passos():
    tela = AppTest.from_function(_pagina).run()
    assert not tela.exception
    texto = "\n".join(m.value for m in tela.markdown)
    for passo in PASSOS:
        assert passo in texto, passo


def test_os_lugares_de_captura_nao_aparecem_como_texto():
    tela = AppTest.from_function(_pagina).run()
    texto = "\n".join(m.value for m in tela.markdown)
    assert "<!--" not in texto
    assert "CAPTURA" not in texto


def test_o_roteiro_tem_um_lugar_de_captura_por_passo():
    roteiro = CAMINHO_DO_ROTEIRO.read_text(encoding="utf-8")
    capturas = [p[1] for p in pedacos_do_roteiro(roteiro) if p[0] == "captura"]
    # Uma por passo (decisão de 15/11/2026). Em 30/11/2026, usar a sua planilha deixou de
    # ser o passo 6 e entrou no passo 1, que tem três: 0 (Início), 1 (exemplo lido) e
    # 2 (área de envio). Da 3 à 6, uma por passo, do 2 ao 5.
    assert capturas == list(range(7))


def test_todo_nome_em_negrito_existe_na_tela():
    roteiro = CAMINHO_DO_ROTEIRO.read_text(encoding="utf-8")
    codigo = "\n".join(
        caminho.read_text(encoding="utf-8")
        for pasta in ("app", "src")
        for caminho in (RAIZ / pasta).rglob("*.py")
    )
    faltando = [
        nome for nome in re.findall(r"\*\*([^*]+)\*\*", roteiro)
        if nome not in codigo
    ]
    assert not faltando, f"nomes do roteiro que a tela não tem: {faltando}"


def test_o_video_aparece_no_topo_quando_o_arquivo_existe():
    # Decisão de 30/11/2026: o roteiro também em vídeo, guardado no repositório.
    from app.como_usar import CAMINHO_DO_VIDEO
    tela = AppTest.from_function(_pagina).run()
    assert not tela.exception
    videos = tela.get("video")
    assert CAMINHO_DO_VIDEO.exists() == (len(videos) == 1)
