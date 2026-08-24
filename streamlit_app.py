"""
streamlit_app.py — porta de entrada da tela do PANDEA
=====================================================

Este arquivo é o começo de tudo quando se abre a ferramenta pelo navegador.
Ele é deliberadamente curto: só resolve onde a biblioteca mora e chama a tela.
Toda a interface está na pasta `app/`, e todo o cálculo está em `src/pandea/`.

O nome do arquivo não é livre. O Streamlit Community Cloud, onde a ferramenta
será publicada, procura sozinho por `streamlit_app.py` na raiz do repositório.
Manter esse nome é o que faz a publicação não exigir configuração nenhuma.

Para abrir a tela na sua máquina:

    .venv\\Scripts\\activate
    streamlit run streamlit_app.py

O navegador abre sozinho. Para fechar, Ctrl+C no terminal.
"""

import sys
from pathlib import Path

# --- Onde está a biblioteca de cálculo -------------------------------------
# O motor do PANDEA mora em `src/pandea/`, e não na mesma pasta deste arquivo.
# Estas linhas dizem ao Python onde procurar, do mesmo jeito que a primeira
# célula dos notebooks faz. Usamos o lugar DESTE arquivo como referência
# (e não a pasta em que o terminal está aberto), para que a tela funcione
# independentemente de onde o comando foi digitado.
CAMINHO_BIBLIOTECA = str(Path(__file__).resolve().parent / "src")
if CAMINHO_BIBLIOTECA not in sys.path:
    sys.path.insert(0, CAMINHO_BIBLIOTECA)

from app.principal import montar_tela  # noqa: E402  (só pode vir depois do sys.path)

montar_tela()
