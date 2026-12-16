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
entrega. Em markdown separado, atualizar o histórico é escrever, não
programar, e a regra fica de uma linha só: entrega que fecha, entrada nova no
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
    "**Ferramenta em construção.** A DDF, o BCC e o CCR já calculam e estão "
    "conferidos contra gabarito publicado; no BCC, a orientação a inputs não "
    "tem número publicado e é conferida por propriedade. No BCC e no CCR, o "
    "output indesejável entra com um dos dois tratamentos, escolhido por quem "
    "calcula. O relatório sai em PDF, com a leitura escrita por quem analisou."
)


O_QUE_E = """
O **PANDEA** é uma ferramenta aberta de análise por envoltória de dados (DEA):
compara unidades produtivas entre si e mede o quanto cada uma está longe das
melhores da amostra. A formulação é a mesma da literatura, e cada modelo só
aparece na tela depois de reproduzir um resultado de referência conhecido,
dentro de uma tolerância declarada.

É parte de um projeto de **Iniciação Científica** em Engenharia de Produção na
Universidade Federal Fluminense, com apoio do CNPq. A evolução do projeto segue
abaixo.
"""


# Pedido da Profa. Lidia em 19/10/2026: a bolsa vem de um projeto da UFRN, e
# o crédito que ela pede é só este agradecimento, sem brasão nem outra regra.
# Os dados do projeto são os do processo da bolsa no CNPq.
AGRADECIMENTOS = """
### Agradecimentos

À Universidade Federal do Rio Grande do Norte (UFRN), pelo projeto
*Despertando talentos femininos em ciência através do Projeto GLOBE: uma
parceria com a Agência Espacial Brasileira*, ao qual a bolsa desta Iniciação
Científica está vinculada (Chamada CNPq nº 31/2023, processo 133016/2026-9).
"""


# Pedido da Profa. Lidia em 16/12/2026: o site precisa ter a declaração de uso
# de IA. O texto é o mesmo do README; a versão completa, nos termos da
# Portaria CNPq nº 2.664, fica na seção 7 do relatório da IC.
USO_DE_IA = """
### Uso de inteligência artificial

O código do PANDEA foi escrito com apoio de inteligência artificial generativa
(Claude Code, da Anthropic), a partir de especificação escrita pela autora. A
escolha dos modelos de DEA e as decisões de método foram da autora com a
orientadora. Os índices calculados são conferidos contra resultados publicados,
por testes que rodam a cada alteração do código. A declaração completa, nos
termos da Portaria CNPq nº 2.664, de 6 de março de 2026, está no relatório de
iniciação científica.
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

    st.divider()

    st.markdown(AGRADECIMENTOS)

    st.divider()

    st.markdown(USO_DE_IA)

    st.divider()

    estilo.convite_de_sugestoes()
