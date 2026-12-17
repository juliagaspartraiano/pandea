"""
referencias.py — a página "Referências"
=======================================

As obras que a ferramenta cita, numa página só. Sugestão da Profa. Lidia em
09/11/2026. Antes, as citações estavam espalhadas: os autores do tratamento do
output indesejável na página de dados, os modelos no README, os trabalhos que
conferem cada modelo em `gabaritos/README.md`, fora da tela.

Fica na seção "Saiba mais" da barra lateral, ao lado de "Sobre o projeto",
porque também não é passo de uso nenhum.

**A lista não está escrita aqui.** Ela mora em `docs/referencias.md`, pelo
mesmo motivo da linha do tempo de `sobre.py`: acrescentar uma referência é
escrever, não programar. Quem citar uma obra nova na tela acrescenta a obra
no arquivo, com a linha que diz onde ela aparece.

Pendente: a referência da eficiência 1 − β da DDF, que a Profa. Lidia vai
mandar. Quando chegar, entra no arquivo, na seção dos modelos.

A declaração de uso de IA fecha a página, depois da lista (pedido de Julia em
17/12/2026). O texto vem de `sobre.py`, para que as duas páginas digam sempre
a mesma coisa.
"""

from pathlib import Path

import streamlit as st

from app import estilo
from app.sobre import USO_DE_IA


CAMINHO_DAS_REFERENCIAS = (
    Path(__file__).resolve().parent.parent / "docs" / "referencias.md"
)


def pagina_referencias():
    """Monta a página "Referências"."""
    estilo.olho("Saiba mais")
    st.title("Referências")

    try:
        texto = CAMINHO_DAS_REFERENCIAS.read_text(encoding="utf-8")
    except OSError:
        # Como em sobre.py: a falta do arquivo não pode virar erro vermelho.
        st.info("A lista de referências não pôde ser carregada agora.", icon="📄")
        return

    # O título de nível 1 do arquivo sai, porque o st.title acima já o dá.
    linhas = texto.splitlines()
    if linhas and linhas[0].startswith("# "):
        linhas = linhas[1:]

    st.markdown("\n".join(linhas))

    st.divider()

    st.markdown(USO_DE_IA)
