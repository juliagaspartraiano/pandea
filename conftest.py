"""
conftest.py: prepara o caminho da biblioteca para a conferência automática

Este arquivo faz parte das FERRAMENTAS DE TRABALHO, e não do sistema. O pytest
o lê sozinho, antes de qualquer teste, só por ele estar na raiz do projeto.

Por que ele existe: o motor do PANDEA mora em `src/pandea/`, e não na raiz. Sem
uma linha dizendo isso, `import pandea` não encontra nada. É o mesmo problema
que o `streamlit_app.py` resolve nas linhas 30 a 32, e a solução aqui é a mesma,
de propósito: dois jeitos diferentes de achar a biblioteca seriam duas coisas
para manter, e uma delas quebraria sem ninguém perceber.

A alternativa seria transformar o projeto em pacote instalável, com
um `[build-system]` no `pyproject.toml`. Fica para quando houver motivo: hoje
ninguém instala o PANDEA, a tela roda do próprio repositório e o notebook
também.
"""

import sys
from pathlib import Path

CAMINHO_BIBLIOTECA = str(Path(__file__).resolve().parent / "src")

if CAMINHO_BIBLIOTECA not in sys.path:
    sys.path.insert(0, CAMINHO_BIBLIOTECA)
