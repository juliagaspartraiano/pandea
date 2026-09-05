"""
sobre.py — a página "Saiba mais"
=================================

A quinta página, e a única que não faz parte do fluxo de uso. As quatro
primeiras são os passos de uma análise, do carregamento da planilha ao
relatório. Esta responde a outra pergunta, feita por quem chegou de fora: o
que é este projeto, e em que pé ele está.

Por isso ela mora numa seção própria da barra lateral, e não numerada como
passo 5. O aviso da página inicial é a porta de entrada dela.

**A linha do tempo não está escrita aqui.** Ela mora em `docs/evolucao.md`, e
o motivo é a frequência: é o texto que muda mais, uma entrada nova a cada
quinzena fechada. Em markdown separado, atualizar o histórico é escrever, não
programar, e a regra fica de uma linha só: quinzena que fecha, entrada nova no
topo do arquivo. Nada mais precisa mudar.
"""

from pathlib import Path

import streamlit as st

from app import estilo


CAMINHO_DA_EVOLUCAO = Path(__file__).resolve().parent.parent / "docs" / "evolucao.md"


# A frase que resume a situação da ferramenta hoje. Mora aqui, e a página
# inicial a importa, para que a tarja de aviso e esta página digam exatamente
# a mesma coisa. Escritas em dois lugares, divergiriam na primeira mudança, e
# um site que se contradiz sobre o próprio estado é pior que um site sem aviso.
#
# Mexer aqui quando um modelo mudar de situação, junto com a tabela VALIDACAO
# em inicio.py e com docs/evolucao.md.
RESUMO_DA_SITUACAO = (
    "**Ferramenta em construção.** A DDF já calcula e está conferida contra "
    "gabarito. O BCC e o CCR ainda não entraram, e o relatório em arquivo "
    "também não."
)


O_QUE_E = """
O **PANDEA** é uma plataforma aberta de análise por envoltória de dados (DEA), a
técnica que compara unidades produtivas entre si e mede o quanto cada uma está
longe das melhores da amostra.

A conta em si não é nova: a formulação é a mesma da literatura. O que costuma
faltar é a porta de entrada. Quem precisa de DEA hoje monta a programação linear
à mão numa planilha, escreve código, ou paga por um programa fechado que não
mostra o que faz por dentro. O PANDEA remove a barreira operacional sem abrir
mão do rigor: uma planilha comum entra, o resultado sai no navegador, e cada
modelo só aparece na tela depois de reproduzir um resultado de referência
conhecido dentro de uma tolerância declarada.

É um projeto de **Iniciação Científica** do curso de Engenharia de Produção da
Universidade Federal Fluminense, com apoio do CNPq.
"""


def _evolucao():
    """Mostra a linha do tempo, lida do markdown."""
    try:
        texto = CAMINHO_DA_EVOLUCAO.read_text(encoding="utf-8")
    except OSError:
        # Falhar aqui não pode derrubar a página: o resto dela continua útil
        # sem o histórico, e um erro vermelho no lugar de um texto assusta mais
        # do que informa.
        st.info(
            "O histórico não pôde ser carregado agora. O resto da página "
            "continua valendo.",
            icon="📄",
        )
        return

    # O título de nível 1 do arquivo sai: quem dá o título da página é o
    # st.title acima, e dois títulos iguais em sequência ficariam repetidos.
    linhas = texto.splitlines()
    if linhas and linhas[0].startswith("# "):
        linhas = linhas[1:]

    st.markdown("\n".join(linhas))


def pagina_sobre():
    """Monta a página "Saiba mais"."""
    estilo.olho("Saiba mais")
    st.title("Sobre o projeto")

    st.warning(RESUMO_DA_SITUACAO, icon="🚧")

    st.markdown(O_QUE_E)

    st.divider()

    _evolucao()
